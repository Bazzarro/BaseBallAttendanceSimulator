import os
import sys
import subprocess
import dash
from dash import html, dcc, callback, Input, Output, State

# Register page with Dash multi-page plugin
dash.register_page(
    __name__, path="/simulator", name="Game Simulator", order=5, title="BAS | Simulator"
)

# Resolve project paths relative to frontend/src/pages/
PAGES_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(PAGES_DIR, "../../../"))
SIMULATOR_SCRIPT = os.path.join(PROJECT_ROOT, "simulator.py")

# Retrosheet 3-letter franchise codes supported in the database
TEAM_CODES = [
    "ANA",
    "ARI",
    "ATH",
    "ATL",
    "BAL",
    "BOS",
    "CHA",
    "CHN",
    "CIN",
    "CLE",
    "COL",
    "DET",
    "HOU",
    "KCA",
    "LAN",
    "MIA",
    "MIL",
    "MIN",
    "NYA",
    "NYN",
    "PHI",
    "PIT",
    "SDN",
    "SEA",
    "SFN",
    "SLN",
    "TBA",
    "TEX",
    "TOR",
    "WAS",
]

DAYS_OF_WEEK = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

# --- Theme Palette (Light Baseball / Scoreboard) ---
CARD_STYLE = {
    "padding": "1.5rem",
    "borderRadius": "12px",
    "backgroundColor": "#ffffff",
    "border": "3px dashed var(--baseball-red)",
    "boxShadow": "var(--box-shadow)",
    "color": "rgb(var(--navy-blue))",
}

LABEL_STYLE = {
    "fontWeight": "600",
    "display": "block",
    "marginBottom": "0.35rem",
    "color": "rgb(var(--navy-blue))",
    "fontSize": "0.9rem",
}

DROPDOWN_STYLE = {
    "color": "rgb(var(--navy-blue))",
}

# --- UI Subcomponents ---


def render_control_panel():
    return html.Div(
        className="simulator-form card",
        style={
            **CARD_STYLE,
            "borderTop": "4px solid var(--baseball-red)",
        },  # Baseball seam red accent
        children=[
            html.H3(
                "Matchup & Lineup Card",
                style={
                    "marginTop": 0,
                    "marginBottom": "1.25rem",
                    "color": "rgb(var(--navy-blue))",
                    "letterSpacing": "0.3px",
                },
            ),
            # Matchup Row
            html.Div(
                style={"display": "flex", "gap": "1rem", "marginBottom": "1rem"},
                children=[
                    html.Div(
                        style={"flex": 1},
                        children=[
                            html.Label("Home Team", style=LABEL_STYLE),
                            dcc.Dropdown(
                                id="sim-home",
                                options=TEAM_CODES,
                                value="BOS",
                                clearable=False,
                                style=DROPDOWN_STYLE,
                            ),
                        ],
                    ),
                    html.Div(
                        style={"flex": 1},
                        children=[
                            html.Label("Visiting Team", style=LABEL_STYLE),
                            dcc.Dropdown(
                                id="sim-vis",
                                options=TEAM_CODES,
                                value="NYA",
                                clearable=False,
                                style=DROPDOWN_STYLE,
                            ),
                        ],
                    ),
                ],
            ),
            # Game Type Row (Regular Season vs Post-Season)
            html.Div(
                style={"marginBottom": "1rem"},
                children=[
                    html.Label("Game Type", style=LABEL_STYLE),
                    dcc.RadioItems(
                        id="sim-gametype",
                        options=[
                            {"label": "Regular Season", "value": "regular"},
                            {"label": "Post-Season", "value": "postseason"},
                        ],
                        value="regular",
                        className="gametype-radio",
                    ),
                ],
            ),
            # Regular-Season-Only Controls (Scheduling + Weather)
            html.Div(
                id="sim-regular-options",
                children=[
                    # Scheduling Row
                    html.Div(
                        style={"display": "flex", "gap": "1rem", "marginBottom": "1rem"},
                        children=[
                            html.Div(
                                style={"flex": 1},
                                children=[
                                    html.Label("Day of Week", style=LABEL_STYLE),
                                    dcc.Dropdown(
                                        id="sim-dow",
                                        options=DAYS_OF_WEEK,
                                        value="Saturday",
                                        clearable=False,
                                        style=DROPDOWN_STYLE,
                                    ),
                                ],
                            ),
                            html.Div(
                                style={"flex": 1},
                                children=[
                                    html.Label("First Pitch", style=LABEL_STYLE),
                                    dcc.RadioItems(
                                        id="sim-dn",
                                        options=[
                                            {"label": "Day Game", "value": "day"},
                                            {"label": "Night Game", "value": "night"},
                                        ],
                                        value="day",
                                        inline=True,
                                        style={"marginTop": "0.55rem"},
                                        labelStyle={
                                            "marginRight": "1.25rem",
                                            "color": "rgb(var(--navy-blue))",
                                            "cursor": "pointer",
                                        },
                                        inputStyle={
                                            "marginRight": "0.4rem",
                                            "accentColor": "var(--field-green)",
                                        },
                                    ),
                                ],
                            ),
                        ],
                    ),
                    # Stitched Divider
                    html.Hr(
                        style={
                            "border": "none",
                            "borderTop": "1px dashed var(--baseball-red)",
                            "opacity": "0.8",
                            "margin": "1.35rem 0",
                        }
                    ),
                    # Weather Row
                    html.H4(
                        "Ballpark Weather",
                        style={
                            "margin": "0 0 0.25rem 0",
                            "color": "var(--leather-brown)",
                            "fontSize": "1.05rem",
                        },
                    ),
                    html.Small(
                        "Displays historical weather impact in Section 2 when Sky, Precipitation, and Temp are all set (does not adjust Section 1's prediction automatically).",
                        style={
                            "color": "#5a6779",
                            "display": "block",
                            "marginBottom": "0.85rem",
                        },
                    ),
                    html.Div(
                        style={"display": "flex", "gap": "1rem", "marginBottom": "1.5rem"},
                        children=[
                            html.Div(
                                style={"flex": 1},
                                children=[
                                    html.Label(
                                        "Sky Condition",
                                        style={**LABEL_STYLE, "fontSize": "0.82rem"},
                                    ),
                                    dcc.Dropdown(
                                        id="sim-sky",
                                        options=["sunny", "cloudy", "overcast", "dome"],
                                        placeholder="e.g. sunny",
                                        style=DROPDOWN_STYLE,
                                    ),
                                ],
                            ),
                            html.Div(
                                style={"flex": 1},
                                children=[
                                    html.Label(
                                        "Precipitation",
                                        style={**LABEL_STYLE, "fontSize": "0.82rem"},
                                    ),
                                    dcc.Dropdown(
                                        id="sim-precip",
                                        options=["none", "drizzle", "rain", "showers", "snow"],
                                        placeholder="e.g. none",
                                        style=DROPDOWN_STYLE,
                                    ),
                                ],
                            ),
                            html.Div(
                                style={"flex": 1},
                                children=[
                                    html.Label(
                                        "Temp (°F)",
                                        style={**LABEL_STYLE, "fontSize": "0.82rem"},
                                    ),
                                    dcc.Input(
                                        id="sim-temp",
                                        type="number",
                                        placeholder="70",
                                        min=0,
                                        max=120,
                                        style={
                                            "width": "100%",
                                            "height": "36px",
                                            "padding": "0 0.6rem",
                                            "borderRadius": "4px",
                                            "border": "2px solid rgb(var(--navy-blue))",
                                            "backgroundColor": "#ffffff",
                                            "color": "rgb(var(--navy-blue))",
                                        },
                                    ),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
            # Post-Season Notice (shown when Post-Season mode is active)
            html.Div(
                id="sim-postseason-notice",
                style={"display": "none"},
                children=[
                    html.Hr(
                        style={
                            "border": "none",
                            "borderTop": "1px dashed var(--baseball-red)",
                            "opacity": "0.8",
                            "margin": "1.15rem 0",
                        }
                    ),
                    html.Div(
                        className="postseason-info-box",
                        children=[
                            html.H4(
                                "October Baseball Mode",
                                className="postseason-info-title",
                            ),
                            html.Ul(
                                className="postseason-info-list",
                                children=[
                                    html.Li(
                                        "Predicts attendance from historical MLB postseason series (Wild Card, DS, LCS, World Series) at the home ballpark."
                                    ),
                                    html.Li(
                                        "Day-of-week, first-pitch, and weather adjustments are omitted due to small postseason sample sizes."
                                    ),
                                    html.Li(
                                        "Secondary ticket prices are unavailable because SeatGeek and Gametime data cover regular-season games."
                                    ),
                                ],
                            ),
                        ],
                    ),
                ],
            ),
            # Action Button (Baseball Red)
            html.Button(
                "Play Ball — Run Simulation",
                id="sim-run-btn",
                n_clicks=0,
                style={
                    "width": "100%",
                    "backgroundColor": "var(--baseball-red)",
                    "color": "#ffffff",
                    "border": "1px solid var(--accent-dark)",
                    "padding": "0.7rem 1.25rem",
                    "borderRadius": "6px",
                    "cursor": "pointer",
                    "fontWeight": "700",
                    "fontSize": "1rem",
                    "letterSpacing": "0.4px",
                    "boxShadow": "0 2px 6px rgba(0, 0, 0, 0.3)",
                },
            ),
        ],
    )


def render_simulator_output():
    return html.Div(
        className="simulator-terminal card",
        style={
            **CARD_STYLE,
            "borderTop": "4px solid var(--field-green)",
        },  # Turf green accent
        children=[
            html.Div(
                style={
                    "display": "flex",
                    "justifyContent": "space-between",
                    "alignItems": "center",
                    "gap": "0.75rem",
                    "flexWrap": "wrap",
                    "marginBottom": "1rem",
                },
                children=[
                    html.H3(
                        "Scoreboard Forecast",
                        style={
                            "margin": 0,
                            "color": "rgb(var(--navy-blue))",
                            "letterSpacing": "0.3px",
                        },
                    ),
                    html.Div(
                        className="scoreboard-badges",
                        children=[
                            html.Span(
                                "REGULAR SEASON",
                                id="sim-mode-badge",
                                className="mode-badge mode-badge--regular",
                            ),
                            html.Span(
                                "LIVE CLI FEED",
                                style={
                                    "fontSize": "0.72rem",
                                    "fontWeight": "700",
                                    "letterSpacing": "1px",
                                    "color": "var(--baseball-red)",
                                    "backgroundColor": "var(--cream-white)",
                                    "padding": "0.25rem 0.6rem",
                                    "borderRadius": "4px",
                                    "border": "1px solid var(--baseball-red)",
                                },
                            ),
                        ],
                    ),
                ],
            ),
            dcc.Loading(
                type="default",
                color="var(--baseball-red)",
                children=html.Pre(
                    id="sim-output-text",
                    style={
                        "backgroundColor": "var(--cream-white)",
                        "color": "rgb(var(--navy-blue))",
                        "border": "2px solid var(--baseball-red)",
                        "fontFamily": "Menlo, Consolas, 'Courier New', monospace",
                        "fontSize": "0.85rem",
                        "lineHeight": "1.5",
                        "padding": "1.25rem",
                        "borderRadius": "6px",
                        "whiteSpace": "pre-wrap",
                        "minHeight": "340px",
                        "maxHeight": "550px",
                        "overflowY": "auto",
                        "margin": 0,
                        "boxShadow": "inset 0 0 12px rgba(0, 0, 0, 0.7)",
                    },
                    children="Select matchup, game type, and ballpark conditions, then click 'Play Ball' to display the attendance & ticket report.",
                ),
            ),
        ],
    )


# --- Master Layout ---

layout = html.Div(
    style={
        "padding": "2rem",
        "maxWidth": "1200px",
        "margin": "0 auto",
        "fontFamily": "system-ui, -apple-system, sans-serif",
    },
    children=[
        html.H1(
            "MLB Game Attendance & Ticket Pricing Simulator",
            style={
                "marginBottom": "0.4rem",
                "color": "var(--baseball-red)",
                "fontWeight": "700",
            },
        ),
        html.P(
            "Run parameterized game forecasts against historical Retrosheet logs and secondary ticket listings.",
            style={
                "color": "rgb(var(--navy-blue))",
                "marginBottom": "1.75rem",
                "fontSize": "1rem",
            },
        ),
        html.Div(
            style={
                "display": "grid",
                "gridTemplateColumns": "repeat(auto-fit, minmax(420px, 1fr))",
                "gap": "1.5rem",
                "alignItems": "start",
            },
            children=[render_control_panel(), render_simulator_output()],
        ),
    ],
)

# --- Callbacks ---


@callback(
    Output("sim-regular-options", "style"),
    Output("sim-postseason-notice", "style"),
    Output("sim-mode-badge", "children"),
    Output("sim-mode-badge", "className"),
    Input("sim-gametype", "value"),
)
def toggle_game_type_mode(game_type):
    if game_type == "postseason":
        return (
            {"display": "none"},
            {"display": "block"},
            "POST-SEASON",
            "mode-badge mode-badge--postseason",
        )
    return (
        {"display": "block"},
        {"display": "none"},
        "REGULAR SEASON",
        "mode-badge mode-badge--regular",
    )


@callback(
    Output("sim-output-text", "children"),
    Input("sim-run-btn", "n_clicks"),
    State("sim-home", "value"),
    State("sim-vis", "value"),
    State("sim-gametype", "value"),
    State("sim-dow", "value"),
    State("sim-dn", "value"),
    State("sim-sky", "value"),
    State("sim-precip", "value"),
    State("sim-temp", "value"),
    prevent_initial_call=True,
)
def run_simulation(n_clicks, home, vis, game_type, dow, dn, sky, precip, temp):
    # Validation: prevent identical matchups
    if home == vis:
        return "Error: Home team and visiting team cannot be the same franchise."

    if not os.path.exists(SIMULATOR_SCRIPT):
        return f"Error: simulator.py could not be found at:\n{SIMULATOR_SCRIPT}"

    selected_type = game_type if game_type in ("regular", "postseason") else "regular"

    # Build CLI command vector
    cmd = [
        sys.executable,
        SIMULATOR_SCRIPT,
        "--home",
        home,
        "--vis",
        vis,
        "--gametype",
        selected_type,
    ]

    if selected_type == "regular":
        cmd.extend(["--dow", dow, "--dn", dn])
        # Weather: only pass flags if all 3 are provided
        if sky and precip and temp is not None:
            cmd.extend(["--sky", str(sky), "--precip", str(precip), "--temp", str(temp)])

    try:
        # Run simulator.py with working directory at PROJECT_ROOT so SQLite DB path resolves properly
        res = subprocess.run(
            cmd, cwd=PROJECT_ROOT, capture_output=True, text=True, timeout=12
        )

        if res.returncode != 0:
            return (
                f"CLI Error (Exit Code {res.returncode}):\n\n{res.stderr or res.stdout}"
            )

        return (
            res.stdout if res.stdout.strip() else "Simulation completed with no output."
        )

    except subprocess.TimeoutExpired:
        return "Error: Simulation timed out after 12 seconds."
    except Exception as exc:
        return f"System Exception during execution:\n{str(exc)}"
