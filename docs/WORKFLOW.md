# Jak probíhá jedna iterace

Každá změna strategie jde stejnou cestou. Díky tomu jsou výsledky porovnatelné
a nikdo nemusí vzpomínat, „co tam vlastně teď je“.

## Role

| Kdo | Co dělá |
|---|---|
| Nikolas | určuje směr, zadává úkoly, schvaluje (merguje) PR |
| Codex | píše kód, dělá PR (jedna změna na PR), řídí se `AGENTS.md` |
| Runner na NASu | sám pustí backtest u PR a po merge udělá `git pull` (`docs/SETUP_RUNNER.md`) |
| Claude / ChatGPT | přemýšlení, review PR, rozbor výsledků |

## Smyčka

1. **Hypotéza jednou větou.**
   Např. „Když vyřadím vstupy při nízkém ADX, ubude ztrátových obchodů v bočním trhu.“
2. **Codex udělá PR** s jednou změnou + řádkem v `docs/DECISIONS.md`.
3. **Backtest se pustí sám.** Runner na NASu otestuje kód z PR na in-sample
   a do PR napíše komentář: čísla vedle předchozího IS běhu, kritéria fáze 1,
   zisk po letech, výstupy a hotový řádek pro `docs/EXPERIMENTS.md`.
4. **Review** (Claude nebo ChatGPT si přečte diff a komentář s výsledkem).
   Rozhodnutí nechat / zahodit. Když nechat: do PR se přidá řádek do
   `docs/EXPERIMENTS.md` se Závěrem (Codexu stačí napsat „zapiš výsledek
   z komentáře do EXPERIMENTS.md, závěr: …“). Když zahodit: PR se zavře.
5. **Merge.** NAS se po merge aktualizuje sám (`git pull`).

Když runner neběží, platí původní ruční postup:

```bash
cd /mnt/tukieNAS/trading
git pull
./scripts/backtest.sh "popis-zmeny"
```

## Zadání odkudkoli

Celá smyčka jde přes GitHub, takže úkol jde zadat z jakéhokoli počítače:

- **Doma:** T3 Code.
- **Jinde (např. pracovní PC):** jen prohlížeč. Codex na webu (chatgpt.com/codex)
  nebo Claude Code na webu, napojené na repo `trading-system`. Na cizí počítač
  se nic neinstaluje, žádné klíče, SSH ani Tailscale.
- Review a merge jde z webu GitHubu nebo z mobilní aplikace.

## Pravidla, která drží výsledky poctivé

- **Pevné období.** In-sample `2021-01-01 → 2025-01-01` na ladění.
  Out-of-sample `2025-01-01 → dnes` se pouští jen občas (`OOS=1`), na kontrolu.
  Kdo ladí na OOS datech, přestane je mít.
- **Stejné poplatky** pokaždé (0.1 % na stranu, nastaveno ve skriptu).
- **Málo obchodů = žádný závěr.** Pod ~100 obchodů v in-sample je rozdíl mezi
  dvěma běhy často jen náhoda. Raději méně filtrů a víc obchodů.
- **Jedna změna najednou.** Když se změní dvě věci, nevíš, která pomohla.

## Kdy přidat druhého bota

Až `spot_swing_01` projde několika iteracemi a jeho výsledek je stabilní
(podobný na in-sample i out-of-sample). Ne dřív.
