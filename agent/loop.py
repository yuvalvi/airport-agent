"""The agent: a tool-calling loop over a swappable model provider.

LLM_PROVIDER in .env picks the model:
  gemini  Google Gemini via google-genai (free tier)          default
  claude  Anthropic Claude via anthropic (paid)               optional extra
  none    keyword router, no AI (agent/router.py)

If the model call fails (no key, quota exhausted, network), the agent answers
with the keyword router instead and says so, so a demo never dead-ends.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

from .prompts import SYSTEM_PROMPT
from .router import Router
from .tools import SCHEMAS, call_tool

load_dotenv()

MAX_TOOL_ROUNDS = 6


@dataclass
class Answer:
    text: str
    tool_calls: list[dict] = field(default_factory=list)  # {"name", "args", "result"}
    provider: str = ""
    note: str | None = None  # e.g. "fell back to keyword mode: quota exceeded"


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

    def ask(self, question: str) -> Answer:
        t = self.types
        contents = self.history + [t.Content(role="user", parts=[t.Part.from_text(text=question)])]
        calls: list[dict] = []
        for _ in range(MAX_TOOL_ROUNDS):
            resp = self._generate(contents)
            contents.append(resp.candidates[0].content)  # keeps thought signatures for the next turn
            if not resp.function_calls:
                self.history = contents
                return Answer(resp.text or "", calls, self.name)
            parts = []
            for fc in resp.function_calls:
                args = dict(fc.args or {})
                result = call_tool(fc.name, args)
                calls.append({"name": fc.name, "args": args, "result": result})
                parts.append(t.Part.from_function_response(name=fc.name, response=result))
            contents.append(t.Content(role="user", parts=parts))
        self.history = contents
        return Answer("I needed too many tool calls to answer that; please narrow the question.", calls, self.name)

    def _generate(self, contents: list):
        """Try models in preference order; on overload (503) or quota (429) move to the next one.
        Starts from the preferred model every call, so a brief overload doesn't stick for the session."""
        from google.genai import errors
        for model in self.models:
            try:
                resp = self.client.models.generate_content(model=model, contents=contents, config=self.config)
                self.model = model  # stay on a model that works for the rest of the conversation
                return resp
            except errors.APIError as e:
                if e.code not in (429, 503) or model == self.models[-1]:
                    raise


DEFAULT_GEMINI = "gemini-3.8-flash,gemini-3.5-flash,gemini-3.5-flash-lite"


class ClaudeProvider:
    name = "claude"

    def __init__(self) -> None:
        import anthropic  # optional: uv sync --extra claude
        if not os.getenv("ANTHROPIC_API_KEY", "").strip():
            raise RuntimeError("ANTHROPIC_API_KEY is empty in .env")
        self.client = anthropic.Anthropic()
        self.model = os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5").strip()
        self.tools = [{"name": s["name"], "description": s["description"], "input_schema": s["parameters"]}
                      for s in SCHEMAS]
        self.history: list[dict] = []

    def ask(self, question: str) -> Answer:
        messages = self.history + [{"role": "user", "content": question}]
        calls: list[dict] = []
        for _ in range(MAX_TOOL_ROUNDS):
            resp = self.client.messages.create(model=self.model, max_tokens=2048, system=SYSTEM_PROMPT,
                                               tools=self.tools, messages=messages)
            messages.append({"role": "assistant", "content": resp.content})
            uses = [b for b in resp.content if b.type == "tool_use"]
            if not uses:
                self.history = messages
                return Answer("".join(b.text for b in resp.content if b.type == "text"), calls, self.name)
            results = []
            for u in uses:
                result = call_tool(u.name, u.input)
                calls.append({"name": u.name, "args": u.input, "result": result})
                results.append({"type": "tool_result", "tool_use_id": u.id, "content": json.dumps(result)})
            messages.append({"role": "user", "content": results})
        self.history = messages
        return Answer("I needed too many tool calls to answer that; please narrow the question.", calls, self.name)


class Agent:
    """One conversation. Keeps history so follow-up questions work."""

    def __init__(self, provider: str | None = None) -> None:
        self.requested = (provider or os.getenv("LLM_PROVIDER", "gemini")).strip().lower()
        self.router = Router()
        self.llm = None
        self.setup_error: str | None = None
        if self.requested in ("gemini", "claude"):
            try:
                self.llm = GeminiProvider() if self.requested == "gemini" else ClaudeProvider()
            except Exception as e:  # missing key or package: run keyword mode instead
                self.setup_error = f"{self.requested} unavailable ({e}); using keyword mode."

    @property
    def mode(self) -> str:
        return self.llm.name if self.llm else "none"

    def ask(self, question: str) -> Answer:
        if self.llm:
            try:
                return self.llm.ask(question)
            except Exception as e:
                text, calls = self.router.answer(question)
                return Answer(text, calls, "none", note=f"{self.llm.name} call failed ({type(e).__name__}: "
                                                        f"{str(e)[:160]}); answered in keyword mode.")
        text, calls = self.router.answer(question)
        return Answer(text, calls, "none", note=self.setup_error)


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
