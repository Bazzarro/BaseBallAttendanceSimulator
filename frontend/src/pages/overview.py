"""
Overview Page - Executive Summary Dashboard
Displays high-level metrics and league-wide attendance trends
"""
import sys
from pathlib import Path

import dash
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from dash import html, callback, Input, Output

# Add parent directories to path to import queries module
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from queries import AttendanceAnalyzer
from components import create_stat_card, create_plot_card

dash.register_page(__name__, path="/", name="Overview", order=1)

# Initialize database analyzer
qa = AttendanceAnalyzer()

# Define a consistent light chart theme.
PLOT_TEMPLATE = "plotly_white"
PLOT_LAYOUT = {
    "paper_bgcolor": "#ffffff",
    "plot_bgcolor": "#ffffff",
    "font": {"color": "#172a45", "family": "Aptos, Segoe UI Variable, Segoe UI, sans-serif"},
    "margin": {"l": 60, "r": 36, "t": 28, "b": 54},
}

# Fetch data for stat cards on page load
try:
    # Get total games count
    games_df = qa._query("SELECT COUNT(*) as total FROM games WHERE gametype = 'regular'")
    total_games = f"{games_df.iloc[0]['total']:,}"

    # Get number of active stadiums
    parks_df = qa._query("SELECT COUNT(DISTINCT park_id) as total FROM games WHERE season >= 2020")
    total_parks = f"{parks_df.iloc[0]['total']}"

    # Get average attendance
    avg_att_df = qa._query(
        "SELECT ROUND(AVG(attendance)) as avg_att FROM games "
        "WHERE gametype = 'regular' AND attendance IS NOT NULL"
    )
    avg_attendance = f"{int(avg_att_df.iloc[0]['avg_att']):,}"

    # Get average runs per game
    avg_runs_df = qa._query(
        "SELECT ROUND(AVG(total_runs), 1) as avg_runs FROM games "
        "WHERE gametype = 'regular' AND total_runs IS NOT NULL"
    )
    avg_runs = f"{avg_runs_df.iloc[0]['avg_runs']}"

except Exception as e:
    print(f"Error loading overview stats: {e}")
    total_games = "N/A"
    total_parks = "N/A"
    avg_attendance = "N/A"
    avg_runs = "N/A"

# Layout
layout = html.Div(
    [
        html.Div(
            [
                html.H1("League Overview"),
                html.P("A historical snapshot of attendance and game-day patterns."),
            ],
            className="overview-heading",
        ),

        # Stat Cards Row
        html.Div(
            [
                create_stat_card("Total Games", total_games, "text-info"),
                create_stat_card("Unique Parks (2020+)", total_parks, "text-success"),
                create_stat_card("Avg Attendance", avg_attendance, "text-primary"),
                create_stat_card("Avg Runs/Game", avg_runs, "text-warning"),
            ],
            className="stat-cards-container",
        ),

        html.Div(
            [
                create_plot_card(
                    plot_id="attendance-trend-graph",
                    title="League attendance trend",
                    class_name="chart-card chart-card--wide",
                ),
                create_plot_card(
                    plot_id="day-of-week-graph",
                    title="Average attendance by weekday",
                ),
                create_plot_card(
                    plot_id="day-night-graph",
                    title="Day vs. night games",
                ),
            ],
            className="chart-grid",
        ),
    ]
)


@callback(
    Output("attendance-trend-graph", "figure"),
    Input("attendance-trend-graph", "id"),
)
def update_attendance_trend(_):
    """Create league-wide attendance trend line chart"""
    try:
        df = qa.attendance_trend()

        # Filter to 2000 and later for cleaner visualization
        df = df[df['season'] >= 2000]

        fig = go.Figure()

        # Add line trace
        fig.add_trace(
            go.Scatter(
                x=df['season'],
                y=df['avg_attendance'],
                mode='lines+markers',
                name='Avg Attendance',
                line=dict(color='#b42335', width=3),
                marker=dict(size=7, color='#b42335', line=dict(width=2, color="#ffffff")),
                hovertemplate='<b>Season: %{x}</b><br>Avg Attendance: %{y:,}<extra></extra>',
            )
        )

        fig.update_layout(
            **PLOT_LAYOUT,
            template=PLOT_TEMPLATE,
            xaxis_title="Season",
            yaxis_title="Average Attendance",
            hovermode="x unified",
            xaxis=dict(
                tickmode='linear',
                tick0=2000,
                dtick=2,
                gridcolor="#f1f4f7",
                zerolinecolor="#cbd5e1",
            ),
            yaxis=dict(
                tickformat=',',
                gridcolor="#e8edf2",
                zerolinecolor="#cbd5e1",
            ),
        )

        return fig
    except Exception as e:
        print(f"Error creating attendance trend: {e}")
        return go.Figure()


@callback(
    Output("day-of-week-graph", "figure"),
    Input("day-of-week-graph", "id"),
)
def update_day_of_week(_):
    """Create day of week bar chart"""
    try:
        df = qa.attendance_by_day_of_week()

        # Order days properly
        day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        df['day_of_week'] = pd.Categorical(df['day_of_week'], categories=day_order, ordered=True)
        df = df.sort_values('day_of_week')

        # Create color scale (weekdays lighter, weekend darker/highlighted)
        colors = ['#dbe4ec', '#dbe4ec', '#dbe4ec', '#dbe4ec', '#94a3b8', '#b42335', '#287a56']

        fig = go.Figure()

        fig.add_trace(
            go.Bar(
                x=df['day_of_week'],
                y=df['avg_attendance'],
                marker=dict(color=colors, line=dict(width=0)),
                hovertemplate='<b>%{x}</b><br>Avg Attendance: %{y:,}<br>Games: %{customdata:,}<extra></extra>',
                customdata=df['games'],
            )
        )

        fig.update_layout(
            **PLOT_LAYOUT,
            template=PLOT_TEMPLATE,
            xaxis_title="Day of Week",
            yaxis_title="Average Attendance",
            showlegend=False,
            yaxis=dict(tickformat=',', gridcolor="#e8edf2", zerolinecolor="#cbd5e1"),
            xaxis=dict(showgrid=False),
        )

        return fig
    except Exception as e:
        print(f"Error creating day of week chart: {e}")
        return go.Figure()


@callback(
    Output("day-night-graph", "figure"),
    Input("day-night-graph", "id"),
)
def update_day_night(_):
    """Create day vs night comparison chart"""
    try:
        df = qa.attendance_day_vs_night()

        day_order = ['day', 'night']
        df['daynight'] = pd.Categorical(df['daynight'], categories=day_order, ordered=True)
        df = df.sort_values('daynight')

        runs_min = float(df['avg_runs'].min())
        runs_max = float(df['avg_runs'].max())
        runs_padding = max((runs_max - runs_min) * 0.75, 0.05)
        attendance_max = float(df['avg_attendance'].max())

        fig = make_subplots(
            rows=2,
            cols=1,
            shared_xaxes=True,
            subplot_titles=("Average attendance", "Average runs/game (zoomed scale)"),
            vertical_spacing=0.16,
            row_heights=[0.55, 0.45],
        )

        fig.add_trace(
            go.Bar(
                x=df['daynight'],
                y=df['avg_attendance'],
                marker_color='#b42335',
                text=[f"{attendance:,.0f}" for attendance in df['avg_attendance']],
                textposition='outside',
                cliponaxis=False,
                hovertemplate='<b>%{x}</b><br>Average attendance: %{y:,}<extra></extra>',
            ),
            row=1,
            col=1,
        )
        fig.add_trace(
            go.Bar(
                x=df['daynight'],
                y=df['avg_runs'],
                marker_color=['#287a56' if game_time == 'day' else '#1f6848' for game_time in df['daynight']],
                text=[f"{runs:.2f}" for runs in df['avg_runs']],
                textposition='outside',
                cliponaxis=False,
                hovertemplate='<b>%{x}</b><br>Average runs/game: %{y:.2f}<extra></extra>',
            ),
            row=2,
            col=1,
        )

        fig.update_layout(
            **{**PLOT_LAYOUT, "margin": {"l": 65, "r": 35, "t": 25, "b": 60}},
            template=PLOT_TEMPLATE,
            showlegend=False,
            bargap=0.45,
            height=560,
        )
        fig.layout.annotations[0].y = 1.08
        fig.layout.annotations[0].yshift = -40
        fig.layout.annotations[1].yshift = 32
        fig.update_xaxes(
            title_text="Game time",
            categoryorder='array',
            categoryarray=day_order,
            showgrid=False,
            row=2,
            col=1,
        )
        fig.update_yaxes(
            title_text="Fans",
            tickformat=',',
            range=[0, attendance_max * 1.3],
            gridcolor="#e8edf2",
            zerolinecolor="#cbd5e1",
            row=1,
            col=1,
        )
        fig.update_yaxes(
            title_text="Runs",
            range=[max(0, runs_min - runs_padding), runs_max + runs_padding * 1.5],
            dtick=0.05 if runs_max - runs_min < 0.1 else None,
            gridcolor="#e8edf2",
            zerolinecolor="#cbd5e1",
            row=2,
            col=1,
        )

        return fig
    except Exception as e:
        print(f"Error creating day vs night chart: {e}")
        return go.Figure()
