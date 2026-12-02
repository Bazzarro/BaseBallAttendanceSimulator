"""Detailed attendance and game-environment analytics."""

import sys
from pathlib import Path

import dash
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from components import create_plot_card
from queries import AttendanceAnalyzer


dash.register_page(
    __name__,
    path="/analytics",
    name="Attendance Analytics",
    order=2,
    title="BAS | Attendance Analytics",
)

qa = AttendanceAnalyzer()
PLOT_TEMPLATE = "plotly_white"
PLOT_LAYOUT = {
    "paper_bgcolor": "#ffffff",
    "plot_bgcolor": "#f8f6f0",
    "font": {
        "color": "rgb(12, 35, 64)",
        "family": "Inter, Segoe UI, Roboto, sans-serif",
    },
    "margin": {"l": 70, "r": 40, "t": 40, "b": 70},
}
AXIS_STYLE = {
    "gridcolor": "#ebe6dc",
    "linecolor": "#0c2340",
    "zerolinecolor": "#d8d0c2",
}


def empty_figure() -> go.Figure:
    return go.Figure(layout={**PLOT_LAYOUT, "template": PLOT_TEMPLATE})


def apply_layout(fig: go.Figure, **kwargs) -> go.Figure:
    fig.update_layout(**PLOT_LAYOUT, template=PLOT_TEMPLATE, **kwargs)
    return fig


layout = html.Div(
    [
        html.H1("Attendance Analytics", style={"margin": "1rem 0 0.4rem"}),
        html.P(
            "Explore the park, weather, capacity, team, and matchup patterns behind attendance.",
            className="analytics-intro",
        ),
        html.Div(
            [
                create_plot_card(
                    "run-factor-graph",
                    "Ballpark Run Factors",
                ),
                create_plot_card(
                    "temperature-attendance-graph",
                    "Runs and Attendance by Temperature",
                ),
                create_plot_card(
                    "recent-team-attendance-graph",
                    "Recent Attendance by Home Team",
                ),
                create_plot_card(
                    "capacity-attendance-graph",
                    "Average Listed Capacity Filled by Season",
                ),
                create_plot_card(
                    "top-matchups-graph",
                    "Top Matchups by Average Attendance",
                ),
            ],
            className="analytics-grid",
        ),
        html.P(
            "Historical comparisons exclude 2020. Park factors are simple game-level averages; capacity uses available park-level listings and may exceed 100% when recorded attendance exceeds listed capacity.",
            className="analytics-note",
        ),
    ]
)


@callback(Output("run-factor-graph", "figure"), Input("run-factor-graph", "id"))
def update_run_factors(_):
    try:
        df = qa.park_run_factors(min_games=50)
        df = df.sort_values("run_factor")
        colors = ["#2e6f40" if value >= 100 else "#8b4513" for value in df["run_factor"]]
        fig = go.Figure(
            go.Bar(
                x=df["run_factor"],
                y=df["park_name"],
                orientation="h",
                marker_color=colors,
                customdata=df[["games", "park_avg_runs", "location"]],
                hovertemplate=(
                    "<b>%{y}</b><br>Run factor: %{x:.1f}<br>"
                    "Avg runs: %{customdata[1]:.2f}<br>Games: %{customdata[0]:,}<br>"
                    "%{customdata[2]}<extra></extra>"
                ),
            )
        )
        apply_layout(
            fig,
            title="100 = league average; above 100 is more hitter-friendly",
            xaxis_title="Run Factor",
            yaxis_title="Ballpark",
            xaxis={**AXIS_STYLE, "zeroline": True, "zerolinewidth": 2, "range": [70, 130]},
            yaxis={**AXIS_STYLE, "automargin": True},
            height=650,
        )
        return fig
    except Exception as exc:
        print(f"Error creating run factor chart: {exc}")
        return empty_figure()


@callback(
    Output("temperature-attendance-graph", "figure"),
    Input("temperature-attendance-graph", "id"),
)
def update_temperature_attendance(_):
    try:
        df = qa.attendance_by_temp_range()
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=df["temp_range"],
                y=df["avg_attendance"],
                name="Avg Attendance",
                marker_color="#c41e3a",
                customdata=df[["games", "avg_runs"]],
                hovertemplate=(
                    "<b>%{x}</b><br>Avg attendance: %{y:,}<br>"
                    "Avg runs: %{customdata[1]:.2f}<br>Games: %{customdata[0]:,}<extra></extra>"
                ),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=df["temp_range"],
                y=df["avg_runs"],
                name="Avg Runs",
                mode="lines+markers",
                line=dict(color="#8b4513", width=3),
                marker=dict(size=9),
                yaxis="y2",
                hovertemplate="<b>%{x}</b><br>Avg runs: %{y:.2f}<extra></extra>",
            )
        )
        apply_layout(
            fig,
            xaxis_title="Game Temperature",
            yaxis=dict(**AXIS_STYLE, title="Average Attendance", tickformat=","),
            yaxis2=dict(
                title="Average Runs",
                side="right",
                overlaying="y",
                showgrid=False,
                tickformat=".2f",
                titlefont={"color": "#8b4513"},
                tickfont={"color": "#8b4513"},
            ),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        return fig
    except Exception as exc:
        print(f"Error creating temperature chart: {exc}")
        return empty_figure()


@callback(
    Output("recent-team-attendance-graph", "figure"),
    Input("recent-team-attendance-graph", "id"),
)
def update_recent_team_attendance(_):
    try:
        df = qa.recent_attendance_by_team(seasons=5)
        df = df.sort_values("avg_attendance")
        fig = go.Figure(
            go.Bar(
                x=df["avg_attendance"],
                y=df["team"],
                orientation="h",
                marker_color="#c41e3a",
                customdata=df[["games", "first_season", "last_season"]],
                hovertemplate=(
                    "<b>%{y}</b><br>Avg attendance: %{x:,}<br>"
                    "Games: %{customdata[0]:,}<br>Seasons: %{customdata[1]}–%{customdata[2]}<extra></extra>"
                ),
            )
        )
        apply_layout(
            fig,
            xaxis={**AXIS_STYLE, "title": "Average Attendance", "tickformat": ","},
            yaxis={**AXIS_STYLE, "title": "Home Team"},
            height=650,
        )
        return fig
    except Exception as exc:
        print(f"Error creating team attendance chart: {exc}")
        return empty_figure()


@callback(
    Output("capacity-attendance-graph", "figure"),
    Input("capacity-attendance-graph", "id"),
)
def update_capacity_attendance(_):
    try:
        df = qa.attendance_capacity_summary()["seasonal"]
        fig = go.Figure(
            go.Scatter(
                x=df["season"],
                y=df["avg_fill_pct"],
                mode="lines+markers",
                line=dict(color="#2e6f40", width=3),
                marker=dict(size=8, color="#2e6f40"),
                customdata=df[["games", "avg_attendance", "avg_capacity"]],
                hovertemplate=(
                    "<b>Season: %{x}</b><br>Avg listed capacity filled: %{y:.1f}%<br>"
                    "Avg attendance: %{customdata[1]:,}<br>Avg listed capacity: %{customdata[2]:,}<br>"
                    "Matched games: %{customdata[0]:,}<extra></extra>"
                ),
            )
        )
        apply_layout(
            fig,
            xaxis={**AXIS_STYLE, "title": "Season", "dtick": 2},
            yaxis={**AXIS_STYLE, "title": "Average Listed Capacity Filled", "ticksuffix": "%"},
        )
        return fig
    except Exception as exc:
        print(f"Error creating capacity chart: {exc}")
        return empty_figure()


@callback(Output("top-matchups-graph", "figure"), Input("top-matchups-graph", "id"))
def update_top_matchups(_):
    try:
        df = qa.top_matchups(top_n=15)
        df = df.sort_values("avg_attendance")
        fig = go.Figure(
            go.Bar(
                x=df["avg_attendance"],
                y=df["matchup"],
                orientation="h",
                marker_color="#8b4513",
                customdata=df[["games", "max_attendance"]],
                hovertemplate=(
                    "<b>%{y}</b><br>Avg attendance: %{x:,}<br>"
                    "Games: %{customdata[0]:,}<br>Max attendance: %{customdata[1]:,}<extra></extra>"
                ),
            )
        )
        apply_layout(
            fig,
            xaxis={**AXIS_STYLE, "title": "Average Attendance", "tickformat": ","},
            yaxis={**AXIS_STYLE, "title": "Home vs Visiting Team", "automargin": True},
            height=650,
        )
        return fig
    except Exception as exc:
        print(f"Error creating matchup chart: {exc}")
        return empty_figure()
