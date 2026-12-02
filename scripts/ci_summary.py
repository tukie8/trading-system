#!/usr/bin/env python3
"""Souhrn backtestu pro komentář v PR (spouští workflow .github/workflows/backtest.yml).

Čte poslední výsledek Freqtrade z adresáře backtest_results, porovná ho
s posledním IS řádkem v docs/EXPERIMENTS.md (verze z main) a vypíše Markdown.
Jen standardní knihovna, běží přímo na NASu.

Použití:
  python3 scripts/ci_summary.py --results DIR --experiments FILE \
      --commit abc1234 --change "popis" [--since EPOCH] [--run-url URL]
"""
import argparse
import json
import sys
import time
import zipfile
from collections import defaultdict
from pathlib import Path

# Kritéria fáze 1 pro IS (docs/ROADMAP.md). Měnit jen spolu s ROADMAP.
MIN_PF_IS = 1.5
MIN_TRADES_IS = 300
MAX_TRADE_SHARE = 0.25


def load_latest(results_dir: Path, since: float) -> dict:
    last = json.loads((results_dir / ".last_result.json").read_text())
    path = results_dir / last["latest_backtest"]
    if path.stat().st_mtime < since:
        sys.exit(f"Poslední výsledek {path.name} je starší než tento běh – backtest asi nic neuložil.")
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as z:
            name = next(n for n in z.namelist()
                        if n.endswith(".json") and "_config" not in n and "meta" not in n)
            return json.loads(z.read(name))
    return json.loads(path.read_text())


def last_is_row(experiments: Path) -> dict | None:
    if not experiments.is_file():
        return None
    cols = ["datum", "commit", "strategie", "obdobi", "zmena", "obchody",
            "win", "zisk", "pf", "dd", "zaver"]
    row = None
    for line in experiments.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= len(cols) and cells[3] == "IS":
            row = dict(zip(cols, cells))
    return row


def fmt(x, digits=2):
    return "–" if x is None else f"{x:.{digits}f}"


def signed(x):
    return f"{x:+.0f}".replace("-", "−")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True, type=Path)
    ap.add_argument("--experiments", type=Path, default=Path("docs/EXPERIMENTS.md"))
    ap.add_argument("--commit", required=True)
    ap.add_argument("--change", required=True)
    ap.add_argument("--since", type=float, default=0)
    ap.add_argument("--run-url", default="")
    a = ap.parse_args()

    data = load_latest(a.results, a.since)
    strategy, s = next(iter(data["strategy"].items()))
    trades = sorted(s.get("trades", []), key=lambda t: str(t.get("close_date", "")))

    n = s.get("total_trades", len(trades))
    wins = s.get("wins", sum(1 for t in trades if t.get("profit_abs", 0) > 0))
    win_pct = 100 * wins / n if n else None
    profit_pct = 100 * s.get("profit_total", 0)
    profit_abs = s.get("profit_total_abs", sum(t.get("profit_abs", 0) for t in trades))
    pf = s.get("profit_factor")
    dd = s.get("max_drawdown_account")
    dd_pct = 100 * dd if dd is not None else None
    cur = s.get("stake_currency", "USDT")

    by_year = defaultdict(float)
    by_exit = defaultdict(lambda: [0, 0.0])
    streak = max_streak = 0
    for t in trades:
        by_year[str(t.get("close_date", ""))[:4]] += t.get("profit_abs", 0)
        e = by_exit[t.get("exit_reason", "?")]
        e[0] += 1
        e[1] += t.get("profit_abs", 0)
        streak = streak + 1 if t.get("profit_abs", 0) < 0 else 0
        max_streak = max(max_streak, streak)

    best = max(trades, key=lambda t: t.get("profit_abs", 0), default=None)
    share = best["profit_abs"] / profit_abs if best and profit_abs > 0 else None

    def ok(cond):
        return "✅" if cond else "❌"

    prev = last_is_row(a.experiments)
    out = [f"### Backtest IS · {strategy} · `{a.commit}`", ""]
    if prev:
        out += [f"| | tento PR | předchozí IS (`{prev['commit']}`, {prev['zmena'][:60]}) |",
                "|---|---|---|",
                f"| Obchody | {n} | {prev['obchody']} |",
                f"| Win % | {fmt(win_pct, 1)} | {prev['win']} |",
                f"| Zisk % | {fmt(profit_pct)} | {prev['zisk']} |",
                f"| Profit factor | {fmt(pf)} | {prev['pf']} |",
                f"| Max DD % | {fmt(dd_pct)} | {prev['dd']} |"]
    else:
        out += ["| | tento PR |", "|---|---|",
                f"| Obchody | {n} |", f"| Win % | {fmt(win_pct, 1)} |",
                f"| Zisk % | {fmt(profit_pct)} |", f"| Profit factor | {fmt(pf)} |",
                f"| Max DD % | {fmt(dd_pct)} |"]
    out.append("")

    share_txt = (f"{ok(share <= MAX_TRADE_SHARE)} ({best['pair']} {100 * share:.0f} %)"
                 if share is not None else "– (celkově bez zisku)")
    out.append(f"**Kritéria fáze 1 (IS):** PF ≥ {MIN_PF_IS} {ok(pf is not None and pf >= MIN_PF_IS)} · "
               f"≥ {MIN_TRADES_IS} obchodů {ok(n >= MIN_TRADES_IS)} · "
               f"největší obchod ≤ {100 * MAX_TRADE_SHARE:.0f} % zisku {share_txt}")
    out.append("")
    out.append(f"**Podle roku ({cur}):** " +
               " · ".join(f"{y} {signed(v)}" for y, v in sorted(by_year.items())))
    out.append(f"**Výstupy:** " + " · ".join(
        f"`{k}` {c}× {signed(v)} {cur}"
        for k, (c, v) in sorted(by_exit.items(), key=lambda kv: -kv[1][0])))
    out.append(f"**Nejdelší série ztrát:** {max_streak}")
    out.append("")

    row = (f"| {time.strftime('%Y-%m-%d', time.gmtime())} | {a.commit} | {strategy} | IS | "
           f"{a.change.replace('|', '/')} | {n} | {fmt(win_pct, 1)} | {fmt(profit_pct)} | "
           f"{fmt(pf)} | {fmt(dd_pct)} | DOPLNIT |")
    out += ["Řádek do `docs/EXPERIMENTS.md` (sloupec Závěr doplní review):", "", "```", row, "```", ""]
    if a.run_url:
        out.append(f"Plný výstup Freqtrade: artefakt v [běhu workflow]({a.run_url}).")
    print("\n".join(out))


if __name__ == "__main__":
    main()
