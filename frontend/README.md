# Baseball Attendance Analytics Dashboard

## Quick Start

### 1. Ensure Database is Built
From the project root directory:
```bash
source venv/bin/activate
python db_setup.py
```

### 2. Run the Dashboard
```bash
cd frontend
./run.sh
```

Or manually:
```bash
source ../venv/bin/activate
cd src
python app.py
```

### 3. Access the Application
Open your browser to: **http://localhost:8050**

---

## Project Structure

```
frontend/
├── src/
│   ├── app.py              # Main Dash application
│   ├── assets/             # CSS styling
│   │   ├── dashboard.css   # Card, layout, and component styles
│   │   ├── header.css      # Header and navigation styles
│   │   └── typography.css  # Text and color styles
│   ├── components/         # Reusable UI components
│   │   ├── __init__.py
│   │   └── cards.py        # Stat cards and plot cards
│   └── pages/              # Dashboard pages
│       ├── __init__.py
│       └── overview.py     # Overview/Executive Summary page
├── requirements.txt        # Python dependencies
└── run.sh                  # Startup script
```

---

## Current Pages

### Overview (Home)
- **Stat Cards**: Total games, active stadiums, avg attendance, avg runs/game, and average listed capacity filled
- **League-Wide Attendance Trend**: Line chart showing attendance from 2000-present
- **Day of Week Analysis**: Bar chart comparing attendance by weekday

### Attendance Analytics
- **Ballpark Run Factors**: Compare historical park scoring environments against the league average
- **Temperature Analysis**: Compare attendance and average runs across temperature ranges
- **Recent Team Attendance**: Rank home-team identifiers across the latest eligible seasons
- **Capacity Trend**: Track average attendance as a percentage of listed stadium capacity
- **Top Matchups**: Rank directional home/visitor matchups by average attendance

### Game Simulator
- **Regular Season & Post-Season Modes**: Toggle between Regular Season (matchup, weekday, day/night, weather factors, and secondary ticket pricing) and Post-Season (pools historical playoff series at the current park; omits weekday/weather factors and regular-season ticket estimates)

---

## Adding New Pages

1. Create a new file in `src/pages/` (e.g., `team_performance.py`)
2. Import required modules:
   ```python
   import dash
   from dash import html, dcc, callback, Input, Output
   ```
3. Register the page:
   ```python
   dash.register_page(__name__, path="/teams", name="Team Performance", order=2)
   ```
4. Define layout and callbacks
5. The page will automatically appear in navigation

---

## Styling Guidelines

Match the light baseball dashboard theme:
- **Baseball red**: `#c41e3a`
- **Navy text and structure**: `#0c2340`
- **Field green**: `#2e6f40`
- **Leather brown**: `#8b4513`
- **Background**: `#f8f6f0`
- **Card background**: `#ffffff`

Use the reusable component functions:
```python
from components import create_stat_card, create_plot_card

# Stat card
create_stat_card("Title", "123,456", "text-info")

# Plot card with loading spinner
create_plot_card("my-graph-id", "Chart Title")
```

---

## Dependencies

- **dash**: Web framework
- **dash-bootstrap-components**: Bootstrap styling for Dash
- **dash-mantine-components**: Additional UI components
- **pandas**: Data manipulation
- **plotly**: Interactive visualizations

---

## Database Connection

Pages import the `AttendanceAnalyzer` class from the parent `queries.py`:
```python
from queries import AttendanceAnalyzer

qa = AttendanceAnalyzer()  # Connects to ../baseball_attendance.db
df = qa.attendance_by_team()
```

---

## Development Tips

- Enable debug mode in `app.py` for hot reloading during development
- Use `print()` statements in callbacks for debugging
- Check browser console for JavaScript errors
- Plotly figures use the light `plotly_white` template with the shared baseball palette
