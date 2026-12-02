# EXPERIMENTS.md

Výsledky backtestů. Jeden řádek na běh, vždy stejné sloupce.
Hodnoty se opisují ze souhrnu, který vypíše `scripts/backtest.sh`
(plný výstup zůstává na NASu v `results/`).

Období: **IS** = 2021-01-01 → 2025-01-01, **OOS** = 2025-01-01 → dnes. Fee 0.1 % na stranu.

| Datum | Commit | Strategie | Období | Změna | Obchody | Win % | Zisk % | Profit factor | Max DD % | Závěr |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-20 | 3400421 | TrendPullbackV1 | IS | baseline (první běh) | 2403 | – | -20.04 | 0.87 | 23.49 | horší než nic: poplatky ~240 USDT (0.1 % × 239 894 USDT objemu) > ztráta 200 USDT, takže hrubá hrana ≈ +4 % za 4 roky; trh +2820 %. Vstupy bez hrany a výstupy (ROI 1–3 %) uřezávají trendy. Výchozí bod pro další změny. |
| 2026-10-21 | a9dce99 | TrendPullbackV1 | IS | výstupy: ROI vypnuto, exit při `close_4h < ema_fast_4h` | 660 | 22.6 | 82.28 | 1.95 | 6.65 | **lepší → nechat.** Exit signál +1382 USDT (444×, Ø +6.2 %), stoploss −559 USDT (216×). Poplatky ~67 USDT místo ~240. Pozor: zisk stojí na pár trendových měsících (2021 +563, 2023 +353; 2022 −73, 2024 −21), nejlepší obchod +235 % (AVAX), 22 ztrát v řadě. |
| 2026-11-27 | 2b683d0 | TrendPullbackV1 | IS | vstup při `close_4h > ema_fast_4h` místo `> ema_slow_4h` (sjednocení s výstupem) | 660 | 22.3 | 82.23 | 1.95 | 6.66 | **stejné → nechat.** Čekaný výsledek: Freqtrade vstupy mezi 4h EMA50 a EMA200 už dřív zahazoval (současný exit signál), takže změna jen zpřesňuje kód. Exit signál +1381 USDT (444×), stoploss −559 USDT (216×), beze změny. Max. série ztrát 30. |
| 2026-12-02 | 277d608 | TrendPullbackV1 | **OOS** | jednorázový OOS test, ladění ukončeno (strategie jako `2b683d0`) | 262 | 16.8 | -12.54 | 0.57 | 13.57 | **neprošlo → zpět do fáze 1.** Kritéria OOS: PF 0.57 < 1.3 ✗, DD 13.57 % ≤ 20 % ✓, 262 ≥ 100 obchodů ✓. Trh −61 %. Exit signál jen +9 USDT (210×, Ø +0.1 %), stoploss −134 USDT (52×). Hrana z IS stála na silných býčích trendech (2021, 2023); mimo ně strategie ztrácí, jak naznačovaly už roky 2022 a 2024. |

Win % zatím nevyplněno (není v souhrnu SUMMARY METRICS).

Závěr: `lepší` / `stejné` / `horší` → co s tím (nechat / vrátit).
