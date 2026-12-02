# Runner na NASu (automatický backtest a deploy)

Po nastavení se backtest na NASu spustí sám u každého PR, který mění bota.
Výsledek přijde jako komentář do PR a po merge se NAS sám aktualizuje (`git pull`).
Úkol jde zadat odkudkoli, třeba z pracovního PC jen přes prohlížeč, a na NAS se nikdo připojovat nemusí.

Runner se k GitHubu připojuje sám ven, takže doma se **neotevírá žádný port**.
Navazuje na `docs/SETUP_NAS.md`: používá stejnou složku `/mnt/tukieNAS/trading`,
stejná data a stejný `scripts/backtest.sh`.

## 0. Bezpečnost: nejdřív tohle

Runner spouští na NASu kód z PR. Repo je teď **veřejné**, takže by si ho kdokoli
mohl forknout, upravit workflow a poslat PR, který poběží u tebe doma.
Workflow cizí forky odmítá, jenže útočník si může ve forku upravit i workflow,
proto samo o sobě nestačí.

Doporučeno: **repo přepnout na soukromé.**
GitHub → `trading-system` → *Settings → General → Danger Zone → Change visibility → Private*.
Codex, T3 Code i deploy klíč na NASu fungují dál stejně.

Pokud má repo zůstat veřejné, je to minimum:
*Settings → Actions → General → Fork pull request workflows from outside collaborators →
Require approval for all outside collaborators*, a cizí běhy nikdy neschvalovat.

## 1. Kontrola před instalací (shell na NASu)

Runner musí běžet pod **stejným uživatelem**, který dnes dělá `git pull` a pouští backtest
(vlastní `/mnt/tukieNAS/trading`, má deploy klíč a smí používat Docker). Přihlas se jako on:

```bash
id                                         # jméno a UID
docker ps                                  # musí projít bez sudo
git -C /mnt/tukieNAS/trading pull --ff-only
python3 --version                          # TrueNAS ho má, stačí 3.10+
```

Pokud něco z toho neprojde, nejdřív oprav to a teprve potom instaluj runner.

## 2. Instalace runneru

Složku dej na pool (ne do systému), aby přežila aktualizace TrueNASu:

```bash
mkdir -p /mnt/tukieNAS/actions-runner && cd /mnt/tukieNAS/actions-runner
```

Na GitHubu: *Settings → Actions → Runners → New self-hosted runner → Linux, x64*.
Zkopíruj odtud příkazy **Download** (curl + tar) a spusť je ve složce výše.
U kroku **Configure** použij token z té stránky, ale s těmito parametry:

```bash
./config.sh --url https://github.com/tukie8/trading-system \
  --token TOKEN_ZE_STRÁNKY \
  --name tukienas \
  --labels nas-trading \
  --unattended
```

Label `nas-trading` je důležitý, workflow podle něj runner hledá.

Pokud `config.sh` spadne na chybějící ICU/`libicu`:

```bash
echo "DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1" >> .env
```

a spusť `config.sh` znovu.

## 3. Spuštění a start po restartu NASu

TrueNAS při aktualizaci přepisuje systém, proto se runner nespouští jako systemd služba,
ale přes *System → Advanced Settings → Init/Shutdown Scripts → Add*:

- **Type:** Command
- **When:** Post Init
- **Command** (nahraď `tukie` uživatelem z kroku 1):

```bash
nohup runuser -u tukie -- bash -c 'cd /mnt/tukieNAS/actions-runner && exec ./run.sh >> runner.log 2>&1' >/dev/null 2>&1 &
```

Teď hned ho spustíš stejným příkazem v shellu pod rootem (nebo jako `tukie` bez `runuser`).
Na GitHubu v *Settings → Actions → Runners* má být `tukienas` **Idle** (zeleně).

## 4. Test

GitHub → *Actions → backtest → Run workflow* (větev `main`, popis třeba `test-runneru`).
Po doběhnutí je v běhu souhrn (tabulka, roky, výstupy) a artefakt s plným výstupem.
Čísla mají sedět s posledním ručním během stejného commitu.

## Co runner dělá a co ne

| Událost | Co se stane |
|---|---|
| PR mění `bots/spot_swing_01/`, `compose/` nebo backtest skripty | IS backtest kódu z PR → komentář do PR + artefakt |
| PR mění jen dokumentaci | nic (zbytečně by vytěžoval NAS) |
| merge do `main` | `git pull --ff-only` v `/mnt/tukieNAS/trading` |
| ruční *Run workflow* | IS backtest zvolené větve |
| OOS | **nikdy automaticky**, jen ručně `OOS=1 ./scripts/backtest.sh` (viz ROADMAP) |

- Kód bere z vlastního checkoutu v `actions-runner/_work`, takže složku `/mnt/tukieNAS/trading` při testu PR nemění.
- Data (`shared/market_data`) a výsledky (`results/`) sdílí s `/mnt/tukieNAS/trading`
  přes proměnnou `RUNTIME_ROOT` v `compose/docker-compose.yml`. Ruční běhy fungují beze změny.
- Běží vždy jen jeden backtest najednou (jeden runner), takže RAM na NASu nepřetíží víc než ruční běh.
  Nový push do stejného PR zruší rozběhnutý backtest a pustí nový.

## Když něco nejde

- **Runner je Offline:** NAS restartoval a init skript neproběhl → spusť příkaz z kroku 3, podívej se do `runner.log`.
- **Deploy spadl na `git pull`:** na NASu někdo editoval soubory (viz *Aktualizace* v `SETUP_NAS.md`).
- **Backtest spadl:** v PR přijde komentář s odkazem na log běhu.
- **Přesun jinam** (třeba na gpu-worker kvůli RAM): stačí tam nainstalovat runner se stejným labelem,
  Docker a data, a nastavit `RUNTIME_ROOT` ve workflow. Na NASu ho pak odregistrovat (`./config.sh remove`).
