# Baseball Attendance Simulator

[![Tests](https://github.com/Bazzarro/BaseBallAttendanceSimulator/actions/workflows/tests.yml/badge.svg)](https://github.com/Bazzarro/BaseBallAttendanceSimulator/actions/workflows/tests.yml)

Predict MLB game attendance and secondary-market ticket prices from 35 seasons of game logs, weather, and scheduling data.

The Baseball Attendance Simulator (BAS) combines historical Retrosheet game logs (1990–2025) with 2026 ticket listings from Gametime and SeatGeek in a single SQLite database. On top of that database it provides:

- **Attendance simulator (CLI):** predicts attendance for a hypothetical game, shows how the weekday and weather move the crowd, and estimates ticket prices for the matchup.
- **Interactive dashboard (Dash):** provides league overview, detailed park/weather/capacity/matchup analytics, and a browser-based simulator.
- **Query benchmark:** measures how much the composite indexes speed up the simulator's queries.

Project website: [BazaGazza/BaseballWebsite](https://github.com/BazaGazza/BaseballWebsite)
Repository: [Bazzarro/BaseBallAttendanceSimulator](https://github.com/Bazzarro/BaseBallAttendanceSimulator)

## Quick start

Requires Python 3.10+.

```bash
git clone https://github.com/Bazzarro/BaseBallAttendanceSimulator.git
cd BaseBallAttendanceSimulator
pip install -r requirements.txt
python db_setup.py              # builds baseball_attendance.db from the CSVs
python simulator.py -i          # start the simulator
```

### Windows PowerShell

The setup script creates `.venv`, installs project dependencies, builds the SQLite
database when needed, and optionally starts the dashboard:

```powershell
.\setup.ps1
.\setup.ps1 -RunDashboard
```

To rebuild the database explicitly:

```powershell
.\setup.ps1 -RebuildDatabase
```

## Usage

### Simulator

Interactive mode prompts for each value and keeps running until you press **Ctrl+C**:

```bash
python simulator.py -i
```

Or run a single prediction with arguments:

```bash
python simulator.py --home BOS --vis NYA --dow Saturday --dn day --sky sunny --precip none --temp 75
```

| Argument | Required | Values |
| :--- | :---: | :--- |
| `--home`, `--vis` | yes | Team code (see below) |
| `--gametype` | no | `regular` (default) or `postseason` |
| `--dow` | regular only | `Monday` … `Sunday` |
| `--dn` | regular only | `day` or `night` |
| `--sky` | no | `sunny`, `cloudy`, `overcast`, `dome` |
| `--precip` | no | `none`, `drizzle`, `rain`, `showers`, `snow` |
| `--temp` | no | Temperature in °F |

The weather arguments are only used when all three are given (and only affect Section 2's informational factor deltas, not Section 1's prediction). In **Post-Season** mode (`--gametype postseason`), the simulator pools Wild Card, Division Series, LCS, World Series, and playoff games, omits day/weather factor analysis, and skips secondary ticket pricing (since the Gametime/SeatGeek datasets only cover regular-season games).

Example output:

```
======================================================
  BASEBALL ATTENDANCE SIMULATOR
======================================================
  Matchup:   NYA at BOS
  Game Type: Regular Season
  Timing:    Saturday (day)
  Weather:   sunny, none, 75°F
------------------------------------------------------

1. ATTENDANCE PREDICTION
------------------------------------------------------

  Predicted Attendance: 35,684
  Expected Range:       32,695 to 37,755
  Stadium Capacity:     94.5% full (35,684 / 37,755)
  Confidence Basis:     Exact Match (n=49)

2. FACTOR IMPACT ANALYSIS
------------------------------------------------------

  Day of Week (Saturday)   : +954 fans
  Weather (sunny, none, Moderate): -1,406 fans

  Note: Separate predictions from Section 1;
        not automatically applied to predicted
        attendance above.

3. SECONDARY TICKET MARKET PREDICTION
------------------------------------------------------

  Predicted Floor Price:   $62.00
  Predicted Average Price: $166.00
  Predicted Ceiling Price: $1,514.00
  Data Source:             Exact Matchup (n=10)

======================================================
```

**Confidence Basis** shows how the prediction was made. The simulator first averages past games with the same matchup, weekday, and day/night. If there are too few of those, it widens the search in steps: matchup + weekday, then matchup only, then the home team's overall average. In Post-Season mode, it falls back across exact matchup (current park) → home team (current park) → home team (all parks) → league postseason average. `n` is the number of games used. 

### Team codes

Codes follow Retrosheet, which marks the league in two-team cities (`NYA` Yankees / `NYN` Mets, `CHA` White Sox / `CHN` Cubs).

| Code | Team | Code | Team | Code | Team |
| :--- | :--- | :--- | :--- | :--- | :--- |
| ARI | Diamondbacks | HOU | Astros | PHI | Phillies |
| ATL | Braves | KCA | Royals | PIT | Pirates |
| BAL | Orioles | ANA | Angels | SDN | Padres |
| BOS | Red Sox | LAN | Dodgers | SFN | Giants |
| CHN | Cubs | MIA | Marlins | SEA | Mariners |
| CHA | White Sox | MIL | Brewers | SLN | Cardinals |
| CIN | Reds | MIN | Twins | TBA | Rays |
| CLE | Guardians | NYN | Mets | TEX | Rangers |
| COL | Rockies | NYA | Yankees | TOR | Blue Jays |
| DET | Tigers | ATH | Athletics | WAS | Nationals |

### Dashboard

```bash
pip install -r frontend/requirements.txt
cd frontend/src
python app.py
```

Then open http://localhost:8050. See [frontend/README.md](frontend/README.md) for adding pages and styling.

The dashboard includes:

- **Overview:** total games, active stadiums, average attendance/runs, capacity fill, attendance trends, and day-of-week comparisons.
- **Attendance Analytics:** ballpark run factors, temperature effects, recent team attendance, seasonal capacity fill, and top matchups.
- **Game Simulator:** browser controls for the home team, visitor, game type (Regular Season or Post-Season), schedule, weather, and a live report generated by `simulator.py`.

### Tests

Install the development requirements and run the test suite from the project root:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The suite currently covers attendance fallbacks, ticket-price fallbacks, capacity clipping, temperature filtering, recent-team attendance, matchup filtering, and factor impacts. The current suite passes 15 tests.

### Benchmark

```bash
python benchmark.py
```

Times four simulator queries with and without the composite indexes, then restores the indexes. Recorded results are in [benchmark_results.md](benchmark_results.md).

### Rebuilding the database

`db_setup.py` won't overwrite an existing database. To rebuild after changing the CSVs:

```bash
python db_setup.py --force
```

## How it works

```
clean_*.csv ──► db_setup.py ──► baseball_attendance.db ──► queries.py ──┬─► simulator.py
                                                                        ├─► frontend/ (Dash)
                                                                        └─► benchmark.py
```

- **`db_setup.py`** creates the schema, loads the CSVs, and links the ticket data to the game data. Ticket sites name games in text ("Pittsburgh Pirates at New York Mets"), so a regex and a team lookup table turn those names into team codes. A venue map does the same for stadium IDs. Gametime prices are stored in cents and converted to dollars.
- **`queries.py`** holds all the SQL in one class, `AttendanceAnalyzer`. Every method runs a parameterized query and returns a pandas DataFrame.
- **`simulator.py`**, the **dashboard**, and **`benchmark.py`** only call `queries.py` or the database; none of them build their own SQL from user input.

### Database

| Table | Rows | Contents |
| :--- | ---: | :--- |
| `games` | 84,430 | One row per game: date, park, teams, attendance, weather, score |
| `parks` | 672 | Every ballpark in the Retrosheet registry |
| `teams` | 36 | Team codes, including historical franchises |
| `team_lookup` | 30 | Full team name → team code |
| `venue_map` | 30 | Ticket-site venue IDs → park code |
| `park_capacity` | 39 | Listed seating capacity for selected ballparks |
| `gametime_events` | 2,437 | 2026 Gametime listings |
| `seatgeek_events` | 2,285 | 2026 SeatGeek listings |

Five views do the analysis: `v_ticket_pricing` (both ticket sources in one table), `v_team_attendance_stats`, `v_matchup_history`, `v_day_of_week_effects`, and `v_weather_impact`. Column definitions and data notes are in [DATA_GUIDE.md](DATA_GUIDE.md).

## Project structure

```
BaseBallAttendanceSimulator/
├── clean_*.csv            # Cleaned source data (games, parks, teams, gametime, seatgeek)
├── park_capacity.csv      # Listed seating capacities for active 2024+ MLB ballparks
├── db_setup.py            # Builds baseball_attendance.db
├── queries.py             # AttendanceAnalyzer: all SQL queries
├── simulator.py           # Command-line simulator
├── benchmark.py           # Index performance benchmark
├── setup.ps1              # Windows virtualenv/setup helper
├── requirements.txt
├── requirements-dev.txt
├── BAS_Technical_Report.pdf
├── frontend/              # Dash dashboard
│   ├── requirements.txt
│   └── src/
│       ├── app.py
│       ├── assets/        # CSS
│       ├── components/    # Stat and chart cards
│       └── pages/         # Dashboard pages
└── tests/                 # Query and simulator pytest coverage
```

`baseball_attendance.db` is generated and not committed.

## Documentation

- [DATA_GUIDE.md](DATA_GUIDE.md): data dictionary, schema, and Retrosheet conventions
- [QUICKSTART.md](QUICKSTART.md): dashboard quick-start and Windows setup guide
- [benchmark_results.md](benchmark_results.md): query performance with and without indexes
- [frontend/README.md](frontend/README.md): dashboard structure and how to add pages
- [BAS_Technical_Report.pdf](BAS_Technical_Report.pdf): technical report

## Known limitations (implemented for phase 2)

- Night games are recorded with `sky = night`, so `"sunny"` weather only applies to day games.
- Fanless `2020` regular-season games and `temp = 0` sentinels are converted to `NULL` on load (`db_setup.py`), and the simulator/analytical views exclude `season = 2020` and `attendance <= 0` so zero-attendance doubleheader placeholders don't skew averages. (`v_ticket_pricing` also excludes Gametime rows with `max_price <= 0`.)
- Secondary-market datasets (`Gametime` and `SeatGeek`) almost exclusively cover regular-season games, so Post-Season mode omits ticket price predictions.

## Troubleshooting

| Problem | Fix |
| :--- | :--- |
| `No module named 'pandas'` or `'dash'` | Install the requirements for the Python you're running (`pip install -r requirements.txt`, plus `frontend/requirements.txt` for the dashboard). |
| `Database not found` | Run `python db_setup.py` from the project root. |
| `Database already exists` | Expected. Use `--force` only if you want to rebuild. |
| `invalid home team` | Use the Retrosheet code, e.g. `SDN` not `SD`. |
| `./run.sh` fails on Windows | It expects a Unix virtual environment. Use the dashboard commands above instead. |

## Team

CS 514 team project by:

- **Grant Trager:** Data collection and cleaning, database design, query layer, simulator, and benchmark
- **Kyle Kline:** Dash application, reusable components, styling, and dashboard analytics
- **Rodolfo Baza Carrillo:** Website content, design support, and coordination
- **Jimmy Ly:** Quality assurance, companion website, and project content
