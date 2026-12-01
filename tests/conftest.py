import sqlite3
from pathlib import Path

import pytest


@pytest.fixture
def test_db(tmp_path: Path) -> Path:
    db_path = tmp_path / "baseball_attendance.db"
    with sqlite3.connect(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE teams (
                team_id TEXT PRIMARY KEY
            );

            CREATE TABLE parks (
                park_id TEXT PRIMARY KEY,
                park_name TEXT,
                city TEXT,
                state TEXT
            );

            CREATE TABLE park_capacity (
                park_id TEXT PRIMARY KEY,
                seating_capacity INTEGER NOT NULL
            );

            CREATE TABLE games (
                game_id TEXT PRIMARY KEY,
                game_date TEXT,
                season INTEGER,
                home_team_id TEXT,
                vis_team_id TEXT,
                day_of_week TEXT,
                daynight TEXT,
                gametype TEXT,
                attendance INTEGER,
                park_id TEXT,
                sky TEXT,
                precip TEXT,
                temp INTEGER,
                total_runs INTEGER
            );

            CREATE TABLE v_ticket_pricing (
                home_team_id TEXT,
                vis_team_id TEXT,
                floor_price REAL,
                ceiling_price REAL,
                avg_price REAL
            );

            CREATE TABLE v_day_of_week_effects (
                home_team_id TEXT,
                day_of_week TEXT,
                impact_vs_baseline INTEGER
            );

            CREATE TABLE v_weather_impact (
                home_team_id TEXT,
                sky TEXT,
                precip TEXT,
                temp_bucket TEXT,
                impact_vs_baseline INTEGER
            );

            INSERT INTO teams(team_id) VALUES ('BOS'), ('NYA'), ('LAN'), ('CHN');
            INSERT INTO parks VALUES ('BOS01', 'Test Park', 'Boston', 'MA');
            INSERT INTO park_capacity VALUES ('BOS01', 40000);
            """
        )
    return db_path
