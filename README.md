# Football Analytics Dashboard

An interactive football analytics dashboard built with **Python, Streamlit, Pandas and Plotly**. The application analyses player statistics and event-level match data to evaluate individual performances, compare players and generate metric-based player rankings.

## Features

### 1. Player Analysis
- Upload player statistics using CSV.
- Upload event-level data using Parquet.
- Integrate additional metrics derived from match events.
- Analyse player performances using multiple statistical metrics.
- Compare players using per-90 statistics.

### 2. Player Rankings

Two ranking approaches are supported:

**Individual Metric Ranking**
- Rank players using individual performance metrics.
- Sort players by their selected metric.
- Switch between raw and per-90 statistics.

**Composite Role Ranking**
- Chance Creator
- Ball Progressor
- Attacking Threat
- Defensive Contributor
- Ball Retention

### 3. Goalkeeper Filtering
- Identify goalkeepers using goalkeeper-specific event data.
- Optionally exclude goalkeepers from outfield player rankings.
- Retain other players without requiring complete position classification.

### 4. Event-Based Metrics

Additional player metrics are engineered from event-level data, including:

- Progressive passes
- Final-third entries
- Progressive final-third entries
- Progressive passes within the final third
- Penalty-area passes
- Successful passes
- Key passes
- Assists

### 5. Interactive Visualisations
- Interactive player ranking tables.
- Team-level player contribution charts.
- Metric-based player comparisons.

## Tech Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Dashboard | Streamlit |
| Data Processing | Pandas, NumPy |
| Visualisation | Plotly |
| Data Storage / Input | CSV, Parquet |
| Event Processing | Custom Python modules |

## Project Structure

```text
football-dashboard/
│
├── app.py
├── pitch_utils.py
│
├── pages/
│   ├── 1_League_Analysis.py
│   ├── 2_Team_Analysis.py
│   ├── 3_Scatter_Analysis.py
│   ├── 4_Player_Analysis.py
│   └── 5_Gameweek_Analysis.py
│
├── utils/
│   ├── __init__.py
│   ├── data_preparation.py
│   ├── player_metrics.py
│   └── ranking_engine.py
│
├── requirements.txt
└── README.md
```

## Installation

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd football-dashboard
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

```bash
streamlit run app.py
```

The dashboard will open in your browser.

## Data Requirements

The application supports:

- **Player statistics:** CSV files containing player-level performance metrics.
- **Event data:** Parquet files containing match events, player information, event types and spatial coordinates.

Event data is optional for player analysis, but required for additional event-derived metrics and event-based goalkeeper identification.

## Usage

1. Launch the Streamlit application.
2. Navigate to the required analysis page.
3. Upload the relevant dataset.
4. Configure the available filters.
5. Explore player rankings, performance metrics and visualisations.

## Future Enhancements

- Advanced player performance evaluation.
- Improved player comparison and scouting tools.
- Team tactical analysis.
- Match and gameweek analysis.
- Advanced football analytics using event-level data.

---

**Football Analytics Dashboard**  
Built with Python and Streamlit.
