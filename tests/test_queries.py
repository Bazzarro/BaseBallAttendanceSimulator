import sqlite3

import pandas as pd
import pytest

from queries import AttendanceAnalyzer


def add_games(db_path, rows):
    with sqlite3.connect(db_path) as conn:
        conn.executemany(
            """
            INSERT INTO games (
                game_id, game_date, season, home_team_id, vis_team_id,
                day_of_week, daynight, gametype, attendance, park_id,
                sky, precip, temp, total_runs
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )


def game_row(index, home="BOS", vis="NYA", dow="Saturday",
             daynight="day", attendance=30000, park="BOS01"):
    return (
        f"g{index}", f"2024-01-{index:02d}", 2024, home, vis,
        dow, daynight, "regular", attendance, park,
        "sunny", "none", 75, 7,
    )


def test_valid_teams(test_db):
    analyzer = AttendanceAnalyzer(str(test_db))
    assert set(analyzer.get_valid_teams()) == {"BOS", "NYA", "LAN", "CHN"}


def test_exact_attendance_match(test_db):
    add_games(test_db, [game_row(i, attendance=30000 + i * 100) for i in range(1, 4)])
    analyzer = AttendanceAnalyzer(str(test_db))

    result = analyzer.simulate_attendance("BOS", "NYA", "Saturday", "day")

    assert result.iloc[0]["match_level"] == "Exact Match"
    assert int(result.iloc[0]["sample_size"]) == 3
    assert int(result.iloc[0]["predicted_attendance"]) == 30200


def test_attendance_fallback_to_matchup_and_day(test_db):
    add_games(
        test_db,
        [game_row(i, daynight="night" if i % 2 else "day", attendance=25000 + i)
         for i in range(1, 5)],
    )
    analyzer = AttendanceAnalyzer(str(test_db))

    result = analyzer.simulate_attendance("BOS", "NYA", "Saturday", "day")

    assert result.iloc[0]["match_level"] == "Matchup + Day of Week"


def test_attendance_fallback_to_matchup_only(test_db):
    add_games(
        test_db,
        [game_row(i, dow="Friday" if i % 2 else "Sunday", attendance=22000 + i)
         for i in range(1, 7)],
    )
    analyzer = AttendanceAnalyzer(str(test_db))

    result = analyzer.simulate_attendance("BOS", "NYA", "Saturday", "day")

    assert result.iloc[0]["match_level"] == "Matchup Only"


def test_attendance_fallback_to_team_baseline(test_db):
    add_games(test_db, [game_row(i, vis="LAN") for i in range(1, 4)])
    analyzer = AttendanceAnalyzer(str(test_db))

    result = analyzer.simulate_attendance("BOS", "NYA", "Saturday", "day")

    assert result.iloc[0]["match_level"] == "Team Baseline"
    assert int(result.iloc[0]["predicted_attendance"]) == 30000


@pytest.mark.parametrize(
    ("room_rows", "expected"),
    [
        ([("BOS", "NYA", 50.0, 150.0, 100.0)], "Exact Matchup"),
        ([("BOS", "LAN", 40.0, 140.0, 90.0)], "Team Average"),
    ],
)
def test_ticket_price_fallback(test_db, room_rows, expected):
    with sqlite3.connect(test_db) as conn:
        conn.executemany(
            "INSERT INTO v_ticket_pricing VALUES (?, ?, ?, ?, ?)",
            room_rows,
        )
    analyzer = AttendanceAnalyzer(str(test_db))

    result = analyzer.predict_ticket_prices("BOS", "NYA")

    assert result.iloc[0]["match_level"] == expected


def test_park_lookup_and_capacity(test_db):
    add_games(test_db, [game_row(1)])
    analyzer = AttendanceAnalyzer(str(test_db))

    park_id = analyzer.get_park_id("BOS")

    assert park_id == "BOS01"
    assert analyzer.get_park_capacity(park_id=park_id) == 40000
    assert analyzer.get_park_capacity(home_team="BOS") == 40000


def test_missing_park_capacity(test_db):
    analyzer = AttendanceAnalyzer(str(test_db))
    assert analyzer.get_park_capacity(park_id="NOPE") is None


def test_factor_impacts(test_db):
    with sqlite3.connect(test_db) as conn:
        conn.execute(
            "INSERT INTO v_day_of_week_effects VALUES (?, ?, ?)",
            ("BOS", "Saturday", 2500),
        )
        conn.execute(
            "INSERT INTO v_weather_impact VALUES (?, ?, ?, ?, ?)",
            ("BOS", "sunny", "none", "Moderate", 1200),
        )
    analyzer = AttendanceAnalyzer(str(test_db))

    result = analyzer.factor_impacts("BOS", "Saturday", "sunny", "none", 75)

    assert result["Factor"].tolist() == [
        "Day of Week (Saturday)",
        "Weather (sunny, none, Moderate)",
    ]
