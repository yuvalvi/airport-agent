"""No-AI fallback (LLM_PROVIDER=none, or when the model is unavailable).

Routes a question to tools with keyword rules and formats the results with
templates. Less conversational than the LLM, but every number is identical
because both paths call the same deterministic tools.
"""

from __future__ import annotations

import re

from . import tools as T

INTENTS = [
    ("out_of_scope", r"\bcost|revenue|financ|budget|\bprice|\bROI\b|return on|lease"),
    ("long_haul", r"long[\s-]?haul"),
    ("unmet", r"unmet|pent[\s-]?up|spill|capacity constrain"),
    ("method", r"methodolog|how (do|does|did) (you|the|it) (score|rank|calculat|comput)|calculat\w* the (investment )?score|scoring"),
    ("pick", r"which (one|single)|only one|just one|one airport|single (best )?airport|\bpick (one|a single)"),
    ("reweight", r"weight|re-?rank|emphasi[sz]e|prioriti[sz]e"),
    ("compare", r"compar|\bvs\.?\b|versus|congestion"),
    ("rank", r"candidate|best|top|rank|strong|opportunit|invest"),
]


class Router:
    def __init__(self) -> None:
        self.last_airports: list[str] = []
        self.last_region: str | None = None
        self.last_intent: str | None = None

    def _airports_in(self, text: str) -> list[str]:
        """Airport codes in the order the question mentions them."""
        known = set(T._scored().iata)
        found: list[tuple[int, str]] = []
        low = text.lower()
        for alias, codes in T.ALIASES.items():
            m = re.search(rf"\b{re.escape(alias)}\b", low)
            if m and len(codes) == 1:
                found.append((m.start(), codes[0]))
        found += [(m.start(), T.current_code(m.group())) for m in re.finditer(r"\b[A-Z]{3}\b", text)
                  if T.current_code(m.group()) in known]
        return list(dict.fromkeys(code for _, code in sorted(found)))

    @staticmethod
    def _hub(code: str) -> str:
        s = T._scored()
        return s.loc[s.iata == code, "hub"].iloc[0]

    def _region_in(self, text: str) -> str | None:
        low = text.lower()
        for name in sorted(T.REGIONS, key=len, reverse=True):
            if name in low:
                return name
        for name in sorted(T.STATE_NAMES, key=len, reverse=True):
            if re.search(rf"\b{name}\b", low):
                return name
        return None

    def answer(self, question: str, progress=lambda _: None) -> tuple[str, list[dict]]:
        airports = self._airports_in(question)
        region = self._region_in(question)
        intent = next((name for name, pat in INTENTS if re.search(pat, question, re.I)), None)
        if len(airports) >= 2 and re.search(r"\bor\b", question) and intent in (None, "rank"):
            intent = "pick"  # "Boston or Bradley?" is a choice, not a comparison
        if intent == "pick" and len(airports) >= 2 and len({self._hub(c) for c in airports}) == 1:
            intent = "rank_listed"  # same tier: scores are comparable, so the normal ranking answers it
        follow_up = not airports and not region
        if follow_up:  # "what about ...?": reuse the airports, region and topic in play
            airports, region = self.last_airports, self.last_region
            intent = intent or self.last_intent
        calls: list[dict] = []

        def run(name: str, **args) -> dict:
            progress(f"Calling {name}({', '.join(f'{k}={v!r}' for k, v in args.items())})")
            out = T.call_tool(name, args)
            calls.append({"name": name, "args": args, "result": out})
            return out

        if intent == "out_of_scope":
            text = ("That is outside what this agent can answer: it has no construction cost, airport revenue, "
                    "financing or lease data. Answering it would need airport financial reports (FAA Form 5100-127, "
                    "CATS), capital improvement plans and cost benchmarks. I can show the demand and capacity side: "
                    "ranking, congestion, load factors and unmet-demand signals.")
        elif intent == "reweight" and region:
            cfg = T.load_config()
            pick = next((n for n in cfg.alternatives if n.split("_")[0] in question.lower()), None)
            weights = cfg.alternatives[pick] if pick else None
            text = fmt_rank(run("rank_airports", region=region, top_n=5, **({"weights": weights} if weights else {})),
                            region)
            if pick:
                text = f"Re-ranked with the **{pick.replace('_', '-')}** weighting {weights}.\n\n" + text
        elif intent == "rank_listed":
            text = fmt_rank(run("rank_airports", airports=airports[:6], top_n=6), " and ".join(airports[:6]))
        elif intent == "pick":
            args = {"airports": airports[:6]} if len(airports) >= 2 else {"region": region} if region else {}
            text = fmt_shortlist(run("shortlist_across_tiers", **args))
        elif intent == "method":
            text = fmt_method(run("explain_methodology"))
        elif intent == "long_haul" and airports:
            text = fmt_long_haul(run("long_haul_share", iata=airports[0]))
        elif intent == "unmet" and airports:
            text = fmt_unmet(run("unmet_demand", iata=airports[0]), run("live_status", iata=airports[0]))
        elif len(airports) >= 2:
            text = fmt_compare(run("compare_airports", airports=airports[:6]))
        elif region and (intent in (None, "rank") or not airports):
            text = fmt_rank(run("rank_airports", region=region, top_n=5), region)
        elif airports:
            text = fmt_profile(run("get_airport_profile", iata=airports[0]))
        else:
            text = ("I couldn't tell which airports or region you mean. Try an IATA code (SFO), a city, "
                    "a state or a region such as 'New England'. I can rank candidates, compare airports, "
                    "compute long-haul share, assess unmet demand and explain the scoring.")
        self.last_airports, self.last_region = airports or self.last_airports, region or self.last_region
        if intent in ("long_haul", "unmet", "compare", "rank", "pick"):
            self.last_intent = intent
        return text, calls


# ---------- formatting ----------

def pct(x, d=1):
    return "n/a" if x is None else f"{x * 100:.{d}f}%"


def num(x):
    if x is None:
        return "n/a"
    return f"{x / 1e6:.1f}M" if abs(x) >= 1e6 else f"{x / 1e3:.0f}K" if abs(x) >= 1e3 else f"{x:.0f}"


def mins(x):
    return "n/a" if x is None else f"{x:.1f} min"


def footer(out: dict) -> str:
    cav = " ".join(out.get("caveats", []))
    return f"\n\n**Assumptions and limits.** Data: {out.get('as_of')}. {cav}"


def fmt_rank(out: dict, region: str) -> str:
    rows = out["data"] or []
    if not rows:
        return "No airports to rank. " + " ".join(out["caveats"])
    label = region if any(ch.isupper() for ch in region) else region.title()  # keep "BOS and JFK" as typed
    lines = [f"**Renovation candidates in {label}, by hub tier** ({out.get('total_ranked')} scored). "
             "Scores compare each airport with its own tier, so read them within a tier.", ""]
    leaders = []
    for tier in ("large", "medium", "small", "nonhub"):
        tier_rows = [r for r in rows if r["hub"] == tier]
        if not tier_rows:
            continue
        lines += [f"**{tier.capitalize()} hubs**", "",
                  "| # | Airport | Score | Passengers | Added (3 yr) | Growth/yr | Load factor | Taxi-out | Confidence |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for r in tier_rows:
            lines.append(f"| {r['position_in_this_list']} | {r['iata']} {r['name']} | {r['score']:.0f} | "
                         f"{num(r['pax_12m'])} | {num(r['added_pax_3y'])} | {pct(r['pax_cagr_3y'])} | "
                         f"{pct(r['load_factor'], 0)} | {mins(r['avg_taxi_out'])} | {r['confidence']} |")
        lines.append("")
        top = tier_rows[0]
        drivers = sorted(((k[:-20], v) for k, v in top.items() if k.endswith("_percentile_vs_peers") and v is not None),
                         key=lambda kv: -kv[1])
        leaders.append(f"{top['iata']} leads the {tier} hubs, driven by "
                       + ", ".join(f"{k.replace('_', ' ')} ({ordinal(v)} percentile)" for k, v in drivers[:2]) + ".")
    return "\n".join(lines + [" ".join(leaders)]) + footer(out)


def fmt_shortlist(out: dict) -> str:
    d = out["data"]
    if not d:
        return " ".join(out["caveats"])
    m = d["measure"]
    lines = [f"**Pick: {d['pick']}.** {d['rule']}", "",
             "| Airport | Tier | US rank in tier | Passengers | Added (3 yr) | Seat gap | Rank by added |",
             "|---|---|---|---|---|---|---|"]
    for r in d["candidates"]:
        lines.append(f"| {r['iata']} {r['name']} | {r['hub']} | {r['us_rank_in_tier']} | "
                     f"{num(r['pax_12m'])} | {num(r['added_pax_3y'])} | {num(r['seat_gap'])} | "
                     f"{r['shortlist_rank_by_added_pax_3y']} |")
    alt = ", ".join(f"{k.replace('_', ' ')}: {v}" for k, v in d["pick_by_measure"].items())
    same = "the same under every measure" if d["same_pick_under_every_measure"] else "measure-dependent"
    lines += ["", f"Scores are read only within a tier; the choice across tiers uses {m.replace('_', ' ')}. "
                  f"Pick by measure ({same}): {alt}."]
    return "\n".join(lines) + footer(out)


def ordinal(x: float) -> str:
    n = int(round(x))
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def fmt_compare(out: dict) -> str:
    rows = out["data"]
    head = "| Metric | " + " | ".join(r["iata"] for r in rows) + " |"
    sep = "|---|" + "---|" * len(rows)
    metrics = [("Passengers (12 mo)", "pax_12m", num), ("Avg taxi-out", "avg_taxi_out", mins),
               ("Departures 15+ min late", "del15_rate", pct), ("Cancelled (any cause)", "cancel_rate", lambda x: pct(x, 2)),
               ("Cancelled (airport/airspace)", "cancel_nas_rate", lambda x: pct(x, 2)),
               ("Airline ops per runway", "ops_per_runway", num), ("Runways", "runways", num),
               ("Load factor", "load_factor", lambda x: pct(x, 0)), ("Congestion pct vs peers", "congestion_percentile_vs_peers", lambda x: "n/a" if x is None else f"{x:.0f}"),
               ("Investment score", "score", lambda x: f"{x:.0f}"), ("Hub size", "hub", str)]
    lines = ["**Comparison**", "", head, sep]
    for label, key, f in metrics:
        lines.append(f"| {label} | " + " | ".join(f(r.get(key)) for r in rows) + " |")
    lines += ["", congestion_verdict(rows)]
    return "\n".join(lines) + footer(out)


def congestion_verdict(rows: list[dict]) -> str:
    """Say which airport leads each congestion signal; they often disagree."""
    signals = [("avg_taxi_out", "taxi-out time"), ("del15_rate", "share of late departures"),
               ("cancel_nas_rate", "airport/airspace cancellations"), ("ops_per_runway", "flights per runway"),
               ("congestion_percentile_vs_peers", "congestion relative to its peer group")]
    leaders: dict[str, list[str]] = {}
    for key, label in signals:
        vals = [(r.get(key), r["iata"]) for r in rows if r.get(key) is not None]
        if len(vals) >= 2:
            leaders.setdefault(max(vals)[1], []).append(label)
    if len(leaders) == 1:
        code, labels = next(iter(leaders.items()))
        return f"{code} is more congested on every signal ({', '.join(labels)})."
    return "The signals disagree: " + "; ".join(f"{c} is higher on {', '.join(ls)}" for c, ls in leaders.items()) + "."


def fmt_long_haul(out: dict) -> str:
    d = out["data"]
    alt = d["same_at_other_threshold"]
    lines = [f"**{d['airport']} long-haul share ({d['threshold_miles']:,}+ miles), {d['period']}:**", "",
             f"- All departures, including cargo: **{pct(d['long_haul_share_all_flights'])}** of {d['departures_all']:,}",
             f"- Passenger flights only: **{pct(d['long_haul_share_passenger_flights'])}** of {d['departures_passenger']:,}",
             f"- Share of departing passengers on long-haul flights: {pct(d['long_haul_share_of_passengers'])}",
             f"- All-cargo departures: {d['all_cargo_departures']:,}",
             f"- At {alt['threshold_miles']:,}+ miles instead: {pct(alt['long_haul_share_all_flights'])} all / "
             f"{pct(alt['long_haul_share_passenger_flights'])} passenger", "",
             "Top long-haul destinations: " + ", ".join(f"{t['dest']} ({t['departures']:,} flights, {t['miles']:,} mi)"
                                                        for t in d["top_long_haul_destinations"])]
    return "\n".join(lines) + footer(out)


def fmt_unmet(out: dict, live: dict) -> str:
    d = out["data"]
    if not d:
        return " ".join(out["caveats"])
    routes = ", ".join(f"{r['dest']} {pct(r['load_factor'], 0)}" for r in d["fullest_routes"][:5])
    ev = live["data"].get("events") or []
    lines = [f"**Unmet demand signals at {d['airport']}:**", "",
             f"- Load factor {pct(d['load_factor'])} ({ordinal(d['load_factor_percentile_vs_peers'])} percentile vs peers)",
             f"- Seat gap: about {num(d['extra_seats_needed_for_target_load_factor'])} more seats a year would be needed "
             f"to bring load factor to {pct(d['target_load_factor'], 0)}",
             f"- Fullest routes: {routes}",
             f"- Departures 15+ min late: {pct(d['del15_rate'])}; avg taxi-out {mins(d['avg_taxi_out_min'])}; "
             f"{num(d['ops_per_runway'])} airline ops per runway ({num(d['runways'])} runways)",
             f"- Passenger growth: {pct(d['pax_cagr_3y'])} a year over 3 years",
             f"- Live FAA status: {live['data'].get('summary', 'unavailable')}" + (f" ({ev[0].get('type')})" if ev else "")]
    return "\n".join(lines) + footer(out)


def fmt_profile(out: dict) -> str:
    r = out["data"]
    if not r:
        return " ".join(out["caveats"])
    return (f"**{r['iata']} {r['name']}** ({r['city']}, {r['state']}; {r['hub']} hub): score **{r['score']:.0f}**, "
            f"{r['us_rank_in_tier']}, confidence {r['confidence']}.\n\n"
            f"- Passengers {num(r['pax_12m'])}, growth {pct(r['pax_cagr_3y'])}/yr, load factor {pct(r['load_factor'], 0)}\n"
            f"- Taxi-out {mins(r['avg_taxi_out'])}, {pct(r['del15_rate'])} late, {num(r['ops_per_runway'])} ops/runway\n"
            f"- Catchment population change since 2020: {pct(r['catchment_growth'])}") + footer(out)


def fmt_method(out: dict) -> str:
    d = out["data"]
    w = ", ".join(f"{k.replace('_', ' ')} {v:g}%" for k, v in d["weights"].items())
    k = "\n".join(f"- **{n.replace('_', ' ')}**: {v}" for n, v in d["kpis"].items())
    return (f"**How the Investment Opportunity Score works.** {d['goal']}\n\n{k}\n\n"
            f"Weights: {w}. {d['peer_group']} {d['missing_data']}\n\nConfidence: {d['confidence']}") + footer(out)
