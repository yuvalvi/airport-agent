"""The agent: a Gemini tool-calling loop (free tier, GEMINI_API_KEY in .env).

The tool schemas in tools.py are provider-neutral: another model would be one small
class with the same ask() method as GeminiProvider.

If no key is configured or a call fails (quota, network),
the agent says so plainly in the chat instead of guessing; the app keeps running.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Callable

from dotenv import load_dotenv

from .grounding import check
from .prompts import SYSTEM_PROMPT
from .tools import SCHEMAS, call_tool

load_dotenv()

MAX_TOOL_ROUNDS = 6

Progress = Callable[[str], None]  # receives short status lines, e.g. for a UI spinner


def _noop(_: str) -> None:
    pass


def describe_call(name: str, args: dict) -> str:
    inner = ", ".join(f"{k}={v!r}" for k, v in (args or {}).items())
    return f"{name}({inner})"


@dataclass
class Answer:
    text: str
    tool_calls: list[dict] = field(default_factory=list)  # {"name", "args", "result"}
    provider: str = ""
    note: str | None = None  # e.g. "Corrected 1 figure(s) that matched no tool result."


class GeminiProvider:
    name = "gemini"

    def __init__(self) -> None:
        from google import genai
        from google.genai import types
        key = os.getenv("GEMINI_API_KEY", "").strip()
        if not key:
            raise RuntimeError("GEMINI_API_KEY is empty in .env")
        self.types = types
        # One short retry only: the library's default back-off waits minutes on free-tier limits.
        # A busy model is better skipped for the next one in GEMINI_MODEL (see _generate).
        self.client = genai.Client(api_key=key, http_options=types.HttpOptions(
            timeout=60_000, retry_options=types.HttpRetryOptions(attempts=2, initial_delay=1, max_delay=4)))
        # Comma-separated list: the first is preferred, the rest are tried when it is busy or rate-limited.
        self.models = [m.strip() for m in os.getenv("GEMINI_MODEL", DEFAULT_GEMINI).split(",") if m.strip()]
        self.model = self.models[0]
        decls = [types.FunctionDeclaration(name=s["name"], description=s["description"],
                                           parameters_json_schema=s["parameters"]) for s in SCHEMAS]
        self.config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[types.Tool(function_declarations=decls)],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            temperature=0.2,
        )
        self.history: list = []

    def ask(self, question: str, progress: Progress = _noop) -> Answer:
        t = self.types
        contents = self.history + [t.Content(role="user", parts=[t.Part.from_text(text=question)])]
        calls: list[dict] = []
        for _ in range(MAX_TOOL_ROUNDS):
            resp = self._generate(contents, progress)
            contents.append(resp.candidates[0].content)  # keeps thought signatures for the next turn
            if not resp.function_calls:
                self.history = contents
                return Answer(resp.text or "", calls, self.name)
            parts = []
            for fc in resp.function_calls:
                args = dict(fc.args or {})
                progress(f"Calling {describe_call(fc.name, args)}")
                result = call_tool(fc.name, args)
                calls.append({"name": fc.name, "args": args, "result": result})
                parts.append(t.Part.from_function_response(name=fc.name, response=result))
            contents.append(t.Content(role="user", parts=parts))
        self.history = contents
        return Answer("I needed too many tool calls to answer that; please narrow the question.", calls, self.name)

    def _generate(self, contents: list, progress: Progress = _noop):
        """Try models in preference order; on overload, timeout or quota errors move to the next one.
        Starts from the preferred model every call, so a brief overload doesn't stick for the session."""
        from google.genai import errors
        for model in self.models:
            progress(f"Asking {model}…")
            try:
                resp = self.client.models.generate_content(model=model, contents=contents, config=self.config)
                self.model = model  # stay on a model that works for the rest of the conversation
                return resp
            except errors.APIError as e:
                # 429 quota, 500/503 overloaded, 504 server deadline: worth trying another model
                if e.code not in (429, 500, 503, 504) or model == self.models[-1]:
                    raise
                progress(f"{model} unavailable ({e.code}); trying the next model")


DEFAULT_GEMINI = "gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3.6-flash"


REPAIR_PROMPT = ("Check before I read this: these figures in your answer match no tool result in this "
                 "conversation: {figures}. Replace each with the value the tools returned, or remove it if no tool "
                 "gives it (background facts must be labelled as background). Reply with the full corrected answer "
                 "only, no preamble.")


class Agent:
    """One conversation. Keeps history so follow-up questions work.

    After the model answers, every figure is checked against the tool results of the
    conversation (agent/grounding.py). If any match nothing, the model gets one chance to
    correct them; anything still unmatched is flagged in the answer's note.
    """

    def __init__(self) -> None:
        self.llm = None
        self.setup_error: str | None = None
        self.seen: list = []  # tool results and arguments so far, for the grounding check
        try:
            self.llm = GeminiProvider()
        except Exception as e:  # missing key: the chat explains how to fix it
            self.setup_error = f"Gemini unavailable: {e}."

    @property
    def mode(self) -> str:
        return self.llm.name if self.llm else "unavailable"

    def ask(self, question: str, progress: Progress = _noop) -> Answer:
        if not self.llm:
            return Answer(f"No model is configured, so I can't answer yet. {self.setup_error} "
                          "Add a free key from Google AI Studio as GEMINI_API_KEY in .env and restart the app.",
                          provider="unavailable")
        try:
            a = self.llm.ask(question, progress)
        except Exception as e:  # quota, network or server error: say so, don't guess
            return Answer(f"The model is unavailable right now ({type(e).__name__}: {str(e)[:160]}). "
                          "Please try again in a minute.", provider=self.llm.name)
        self.seen += [x for c in a.tool_calls for x in (c["result"], c["args"])]
        return self._grounded(a, question, progress)

    def _grounded(self, a: Answer, question: str, progress: Progress) -> Answer:
        g = check(a.text, self.seen, question=question)
        if g.ok:
            return a
        progress(f"Checking figures: {len(g.ungrounded)} not found in tool results; asking the model to correct them")
        try:
            fixed = self.llm.ask(REPAIR_PROMPT.format(figures=", ".join(g.ungrounded)), progress)
        except Exception:  # keep the first answer, flagged, rather than losing it
            return Answer(a.text, a.tool_calls, a.provider,
                          note=f"Not found in tool results, treat with care: {', '.join(g.ungrounded)}.")
        self.seen += [x for c in fixed.tool_calls for x in (c["result"], c["args"])]
        g2 = check(fixed.text, self.seen, question=question)
        better = fixed if fixed.text.strip() and len(g2.ungrounded) <= len(g.ungrounded) else a
        left = g2.ungrounded if better is fixed else g.ungrounded
        note = (f"Corrected {len(g.ungrounded) - len(left)} figure(s) that matched no tool result."
                if better is fixed and len(left) < len(g.ungrounded) else None)
        if left:
            note = ((note + " ") if note else "") + (f"Not found in tool results, treat with care: {', '.join(left)}.")
        return Answer(better.text, a.tool_calls + fixed.tool_calls, a.provider, note=note)


if __name__ == "__main__":  # quick CLI: uv run python -m agent.loop
    agent = Agent()
    print(f"mode: {agent.mode}" + (f" ({agent.setup_error})" if agent.setup_error else ""))
    while True:
        try:
            q = input("\nyou> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q:
            a = agent.ask(q)
            print(f"\n[{a.provider}; tools: {', '.join(c['name'] for c in a.tool_calls) or 'none'}]"
                  + (f"\n[{a.note}]" if a.note else ""))
            print(a.text)
