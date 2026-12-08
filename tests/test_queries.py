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
             daynight="day", attendance=30000, park="BOS01", season=2024,
             temp=75, total_runs=7, gametype="regular"):
    return (
        f"g{index}", f"{season}-01-{index:02d}", season, home, vis,
        dow, daynight, gametype, attendance, park,
        "sunny", "none", temp, total_runs,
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


def test_temperature_range_excludes_2020(test_db):
    add_games(
        test_db,
        [
            game_row(1, season=2020, temp=95, total_runs=12),
            game_row(2, season=2024, temp=95, total_runs=8),
            game_row(3, season=2024, temp=55, total_runs=6),
        ],
    )
    analyzer = AttendanceAnalyzer(str(test_db))

    result = analyzer.attendance_by_temp_range()

    assert result["temp_range"].tolist() == ["50-59°F", "90°F+"]
    assert result.loc[result["temp_range"] == "90°F+", "games"].iloc[0] == 1


def test_recent_attendance_by_team_excludes_2020(test_db):
    add_games(
        test_db,
        [
            game_row(1, season=2020, home="BOS", attendance=50000),
            game_row(2, season=2024, home="BOS", attendance=30000),
            game_row(3, season=2025, home="BOS", attendance=40000),
            game_row(4, season=2025, home="NYA", attendance=35000),
        ],
    )
    analyzer = AttendanceAnalyzer(str(test_db))

    result = analyzer.recent_attendance_by_team(seasons=2)

    bos = result[result["team"] == "BOS"].iloc[0]
    assert bos["avg_attendance"] == 35000
    assert bos["first_season"] == 2024
    assert bos["last_season"] == 2025


def test_capacity_summary_reports_fill_and_coverage(test_db):
    add_games(
        test_db,
        [
            game_row(1, attendance=30000, season=2024),
            game_row(2, attendance=40000, season=2024),
            game_row(3, attendance=50000, season=2020),
            game_row(4, attendance=25000, season=2024, park="NOPE"),
        ],
    )
    analyzer = AttendanceAnalyzer(str(test_db))

    result = analyzer.attendance_capacity_summary()

    overall = result["overall"].iloc[0]
    assert overall["matched_games"] == 2
    assert overall["attendance_games"] == 3
    assert overall["avg_fill_pct"] == 87.5
    assert overall["coverage_pct"] == 66.7
    assert result["seasonal"]["season"].tolist() == [2024]


def test_top_matchups_excludes_2020(test_db):
    add_games(
        test_db,
        [
            *[game_row(i, season=2020, attendance=50000) for i in range(1, 11)],
            *[game_row(i + 10, season=2024, attendance=30000) for i in range(1, 11)],
        ],
    )
    analyzer = AttendanceAnalyzer(str(test_db))

    result = analyzer.top_matchups()

    assert len(result) == 1
    assert result.iloc[0]["avg_attendance"] == 30000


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


def test_postseason_attendance_exact_matchup_clipped(test_db):
    add_games(
        test_db,
        [
            game_row(1, gametype="lcs", attendance=39000),
            game_row(2, gametype="worldseries", attendance=42000),
        ],
    )
    analyzer = AttendanceAnalyzer(str(test_db))

    result = analyzer.simulate_attendance(
        "BOS", "NYA", "Saturday", "night", game_type="postseason"
    )

    assert result.iloc[0]["match_level"] == "Postseason – Exact Matchup"
    assert int(result.iloc[0]["sample_size"]) == 2
    assert int(result.iloc[0]["predicted_attendance"]) == 40000
    assert int(result.iloc[0]["high_estimate"]) == 40000


def test_postseason_attendance_fallback_to_home_team(test_db):
    add_games(
        test_db,
        [
            game_row(1, vis="LAN", gametype="divisionseries", attendance=38000),
            game_row(2, vis="CHN", gametype="lcs", attendance=39000),
        ],
    )
    analyzer = AttendanceAnalyzer(str(test_db))

    result = analyzer.simulate_attendance(
        "BOS", "NYA", "Saturday", "night", game_type="postseason"
    )

    assert result.iloc[0]["match_level"] == "Postseason – Home Team"
    assert int(result.iloc[0]["predicted_attendance"]) == 38500
