"""One-page scouting brief (HTML for printing, Markdown for chat) built from the same numbers as the app."""

from __future__ import annotations

from datetime import date
from html import escape

from c9scout.analysis import OperatorProfile, Spot, wilson
from c9scout.counters import counter_for, operator_counter


def _when(t: float) -> str:
    return "buy phase" if t < 0 else f"~{t:.0f}s in"


def brief_markdown(team: str, map_name: str, side: str, scope: str, rounds: int, maps: int,
                   spots: list[Spot], op: OperatorProfile) -> str:
    lines = [
        f"# {team} · {map_name.title()} · {side}",
        f"Habitual brief · {scope} · {rounds} rounds across {maps} maps · prepared {date.today():%d %b %Y}",
        "",
        "## Repeated setups",
    ]
    if not spots:
        lines.append("Nothing repeats in 30% or more of rounds in this sample.")
    for s in spots:
        lo, hi = s.ci
        lines += [
            f"- **{s.label}, {s.callout}**: {s.rate:.0%} of rounds ({s.rounds_with}/{s.rounds_total}, "
            f"range {lo:.0%}–{hi:.0%}, {s.games} maps), next-map forecast {s.expected:.0%}. "
            f"{s.players}, {_when(s.median_t)}.",
            f"  - Counter: {counter_for(s.label, s.callout)}",
        ]
    lines += ["", "## Operator"]
    if op.op_rounds:
        lo, hi = wilson(op.op_rounds, op.rounds_total)
        main, n = op.holders[0]
        lines.append(f"- In {op.buy_rate:.0%} of non-pistol rounds ({op.op_rounds}/{op.rounds_total}, range "
                     f"{lo:.0%}–{hi:.0%}). Main holder {main} ({n / op.op_rounds:.0%}).")
        for s in op.spots[:3]:
            lines.append(f"- 0–20s: {s.label} at {s.callout} in {s.rate:.0%} of Operator rounds "
                         f"({s.rounds_with}/{s.rounds_total}).")
        if op.spots:
            s = op.spots[0]
            lines.append(f"  - Counter: {operator_counter(s.label, s.callout, s.rate)}")
    else:
        lines.append("- No Operator rounds in this sample.")
    lines += ["", "_Positions are where the player stood when using the ability. Counters are suggestions, "
              "not proven effects. Source: official GRID data._"]
    return "\n".join(lines)


def brief_html(team: str, map_name: str, side: str, scope: str, rounds: int, maps: int,
               spots: list[Spot], op: OperatorProfile) -> str:
    rows = "".join(
        f"<tr><td><b>{escape(s.label)}</b><br><span>{escape(s.callout)}</span></td>"
        f"<td class=n>{s.rate:.0%}</td><td class=n>{s.rounds_with}/{s.rounds_total}</td>"
        f"<td class=n>{s.ci[0]:.0%}–{s.ci[1]:.0%}</td><td class=n>{s.expected:.0%}</td>"
        f"<td>{escape(s.players)}<br><span>{_when(s.median_t)}</span></td>"
        f"<td>{escape(counter_for(s.label, s.callout))}</td></tr>"
        for s in spots
    ) or "<tr><td colspan=7>Nothing repeats in 30% or more of rounds in this sample.</td></tr>"
    if op.op_rounds:
        lo, hi = wilson(op.op_rounds, op.rounds_total)
        main, n = op.holders[0]
        op_html = (f"<p>Operator in <b>{op.buy_rate:.0%}</b> of non-pistol rounds ({op.op_rounds}/{op.rounds_total}, "
                   f"range {lo:.0%}–{hi:.0%}). Main holder <b>{escape(main)}</b> ({n / op.op_rounds:.0%}).</p><ul>"
                   + "".join(f"<li>0–20s: {escape(s.label)} at <b>{escape(s.callout)}</b> in {s.rate:.0%} of "
                             f"Operator rounds ({s.rounds_with}/{s.rounds_total})</li>" for s in op.spots[:3])
                   + "</ul>")
        if op.spots:
            s = op.spots[0]
            op_html += f"<p><b>Counter:</b> {escape(operator_counter(s.label, s.callout, s.rate))}</p>"
    else:
        op_html = "<p>No Operator rounds in this sample.</p>"
    return f"""<!doctype html><html><head><meta charset="utf-8">
<title>{escape(team)} · {escape(map_name.title())} · {escape(side)}</title>
<style>
body {{ font-family: -apple-system, "Segoe UI", Roboto, Arial, sans-serif; color: #111; margin: 28px; font-size: 12.5px; }}
h1 {{ font-size: 20px; margin: 0; }} h2 {{ font-size: 14px; border-bottom: 1px solid #ccc; padding-bottom: 4px; margin-top: 20px; }}
.sub {{ color: #555; margin: 2px 0 12px; }} span {{ color: #555; }}
table {{ width: 100%; border-collapse: collapse; }} th, td {{ border-bottom: 1px solid #ddd; padding: 6px 6px 6px 0; vertical-align: top; text-align: left; }}
th {{ font-size: 11px; color: #555; font-weight: 600; }} .n {{ text-align: right; white-space: nowrap; }}
.foot {{ color: #666; font-size: 10.5px; margin-top: 18px; }}
@media print {{ body {{ margin: 12mm; }} }}
</style></head><body>
<h1>{escape(team)} · {escape(map_name.title())} · {escape(side)}</h1>
<div class="sub">Habitual brief · {escape(scope)} · {rounds} rounds across {maps} maps · prepared {date.today():%d %b %Y}</div>
<h2>Repeated setups</h2>
<table><thead><tr><th>Utility</th><th class=n>Rate</th><th class=n>Rounds</th><th class=n>Range</th><th class=n>Next map</th><th>Who / when</th><th>Counter</th></tr></thead>
<tbody>{rows}</tbody></table>
<h2>Operator</h2>{op_html}
<div class="foot">Positions are where the player stood when using the ability. "Next map" is a forecast pulled toward
the league rate when the sample is small. Counters are suggestions, not proven effects. Source: official GRID data,
Sky's The Limit 2026. VALORANT is a trademark of Riot Games, Inc.</div>
</body></html>"""
