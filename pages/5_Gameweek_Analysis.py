
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np

from pitch_utils import empty_pitch_figure


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(layout="wide")
st.title("📅 Gameweek Analysis")
st.caption(
    "Match-by-match trends and per-match passing / defensive "
    "networks, built from the raw event data."
)


# ============================================================
# LOAD EVENT DATA
# ============================================================

@st.cache_data(show_spinner="Loading event data...")
def load_events(file):
    df = pd.read_parquet(file)
    df = df.loc[:, ~df.columns.str.contains("^Unnamed")]
    return df


# ============================================================
# OWN GOALS + SHOTS ON TARGET
# ============================================================

OWN_GOAL_X_MAX = 30

GK_MARKERS = [
    "Keeper pick-up",
    "Claim",
    "Punch",
    "Smother",
    "Keeper Sweeper",
    "Cross not claimed"
]


def add_shot_flags(events: pd.DataFrame) -> pd.DataFrame:

    df = events.reset_index(drop=True).copy()

    # Own goals
    df["is_own_goal"] = (
        (df["type"] == "Goal") &
        (df["x"] < OWN_GOAL_X_MAX)
    )

    # Identify opponents
    def opponent(game, team):
        parts = [p.strip() for p in str(game).split(" vs ")]

        if len(parts) == 2:
            return next((p for p in parts if p != team), None)

        return None

    opp_map = {
        (g, t): opponent(g, t)
        for g, t in df[["game", "team"]]
        .drop_duplicates()
        .itertuples(index=False)
    }

    df["opponent"] = [
        opp_map[(g, t)]
        for g, t in zip(df["game"], df["team"])
    ]

    df["is_goal_event"] = df["type"] == "Goal"

    # Own goal benefits the opponent
    df["benefiting_team"] = np.where(
        df["is_own_goal"],
        df["opponent"],
        df["team"]
    )

    # Goalkeeper identification
    gks = set(
        df.loc[
            df["type"].isin(GK_MARKERS),
            "playerName"
        ].dropna()
    )

    saved_by_gk = pd.Series(False, index=df.index)

    for i in df.index[df["type"] == "Attempt Saved"]:

        r = df.loc[i]

        win = df.loc[max(i - 2, 0): i + 3]

        win = win[
            (win["type"] == "Save") &
            (win["team"] != r["team"]) &
            (win["game_id"] == r["game_id"])
        ]

        if len(win):

            j = win.index[
                np.argmin(np.abs(win.index - i))
            ]

            saved_by_gk.loc[i] = (
                df.loc[j, "playerName"] in gks
            )

    # Shots on target
    has_goalmouth = (
        df["Goal_Mouth_Y"].fillna(0) > 0
    )

    saved_on_target = (
        (df["type"] == "Attempt Saved") &
        (has_goalmouth | saved_by_gk)
    )

    goal_on_target = (
        (df["type"] == "Goal") &
        ~df["is_own_goal"]
    )

    df["is_on_target"] = (
        saved_on_target | goal_on_target
    )

    # Exclude own goals from clean shots
    df["is_shot_clean"] = (
        df["is_shot"]
        .fillna(False)
        .astype(bool) &
        ~df["is_own_goal"]
    )

    return df


# ============================================================
# BUILD MATCH-LEVEL SUMMARY
# ============================================================

@st.cache_data(show_spinner="Building match-level summary...")
def build_match_summary(events: pd.DataFrame) -> pd.DataFrame:

    events = add_shot_flags(events)

    # --------------------------------------------------------
    # Aggregation function
    # --------------------------------------------------------

    def agg(g):

        passes = g[g["type"] == "Pass"]

        completed = int(
            (passes["outcomeType"] == "Successful").sum()
        )

        attempted = len(passes)

        return {
            "Field_Tilt_%": (
                g["Field_Tilt_%"].iloc[0]
                if "Field_Tilt_%" in g.columns else None
            ),

            "PPDA": (
                g["PPDA"].iloc[0]
                if "PPDA" in g.columns else None
            ),

            "Shots": int(g["is_shot_clean"].sum()),

            "Shots_On_Target": int(
                g["is_on_target"].sum()
            ),

            "High_Turnovers": (
                g["high_turnovers"].sum()
                if "high_turnovers" in g.columns else None
            ),

            "Passes_Attempted": attempted,

            "Passes_Completed": completed,

            "Pass_Accuracy_%": (
                round(100 * completed / attempted, 2)
                if attempted else 0
            ),

            "Shot_Ending_Sequences": (
                g["Shot_ending_passing_sequence"].sum()
                if "Shot_ending_passing_sequence" in g.columns
                else None
            ),

            "Goal_Ending_Sequences": (
                g["Goal_ending_passing_sequence"].sum()
                if "Goal_ending_passing_sequence" in g.columns
                else None
            )
        }

    # --------------------------------------------------------
    # Aggregate each match and team
    # --------------------------------------------------------

    rows = []

    for (game_id, game, team), g in events.groupby(
        ["game_id", "game", "team"],
        sort=False
    ):

        rows.append({
            "game_id": game_id,
            "game": game,
            "team": team,
            **agg(g)
        })

    summary = pd.DataFrame(rows)

    if summary.empty:
        return summary

    # --------------------------------------------------------
    # Goals credited to benefiting team
    # --------------------------------------------------------

    goals = (
        events[events["is_goal_event"]]
        .groupby(["game_id", "benefiting_team"])
        .size()
        .rename("Goals")
        .reset_index()
        .rename(columns={"benefiting_team": "team"})
    )

    summary = summary.merge(
        goals,
        on=["game_id", "team"],
        how="left"
    )

    summary["Goals"] = (
        summary["Goals"]
        .fillna(0)
        .astype(int)
    )

    # --------------------------------------------------------
    # Opponent and venue
    # --------------------------------------------------------

    home = (
        summary["game"]
        .str.split(" vs ")
        .str[0]
        .str.strip()
    )

    away = (
        summary["game"]
        .str.split(" vs ")
        .str[1]
        .str.strip()
    )

    is_home = summary["team"] == home

    summary["Opponent"] = np.where(
        is_home,
        away,
        home
    )

    summary["Venue"] = np.where(
        is_home,
        "H",
        "A"
    )

    # --------------------------------------------------------
    # Match number per team
    # --------------------------------------------------------

    summary = summary.sort_values(
        ["team", "game_id"]
    ).reset_index(drop=True)

    summary["Match_No"] = (
        summary.groupby("team")
        .cumcount() + 1
    )

    return summary


# ============================================================
# PASSING NETWORK
# ============================================================

@st.cache_data(show_spinner=False)
def starting_xi_for(events, game_id, team):

    m = events[
        (events["game_id"] == game_id) &
        (events["team"] == team)
    ]

    subs_on = set(
        m.loc[
            m["type"] == "SubstitutionOn",
            "playerName"
        ]
    )

    return [
        p for p in m["playerName"].dropna().unique()
        if p not in subs_on
    ]


@st.cache_data(show_spinner="Building passing network...")
def passing_network(events, game_id, team):

    m = events[
        (events["game_id"] == game_id) &
        (events["team"] == team)
    ].sort_values(
        ["periodId", "minute", "second"]
    ).reset_index(drop=True)

    xi = starting_xi_for(events, game_id, team)

    m_xi = m[m["playerName"].isin(xi)]

    avg_pos = m_xi.groupby("playerName")[["x", "y"]].mean()

    touches = (
        m_xi.groupby("playerName")
        .size()
        .rename("touches")
    )

    nodes = avg_pos.join(touches)

    edges = {}

    for i in range(len(m) - 1):

        row = m.iloc[i]
        nxt = m.iloc[i + 1]

        if (
            row["type"] == "Pass" and
            row["outcomeType"] == "Successful" and
            row["playerName"] in xi and
            nxt["playerName"] in xi and
            nxt["periodId"] == row["periodId"] and
            nxt["playerName"] != row["playerName"]
        ):

            key = tuple(
                sorted([
                    row["playerName"],
                    nxt["playerName"]
                ])
            )

            edges[key] = edges.get(key, 0) + 1

    return nodes, edges


# ============================================================
# DEFENSIVE NETWORK
# ============================================================

@st.cache_data(show_spinner="Building defensive network...")
def defensive_network(events, game_id, team):

    def_types = [
        "Tackle",
        "Interception",
        "Clearance",
        "Aerial",
        "BallRecovery"
    ]

    m = events[
        (events["game_id"] == game_id) &
        (events["team"] == team)
    ].sort_values(
        ["periodId", "minute", "second"]
    ).reset_index(drop=True)

    xi = starting_xi_for(events, game_id, team)

    dm = m[
        m["type"].isin(def_types)
    ].reset_index(drop=True)

    dm_xi = dm[
        dm["playerName"].isin(xi)
    ]

    avg_pos = dm_xi.groupby("playerName")[["x", "y"]].mean()

    n_actions = (
        dm_xi.groupby("playerName")
        .size()
        .rename("n_actions")
    )

    dominant_type = (
        dm_xi.groupby("playerName")["type"]
        .agg(lambda s: s.value_counts().idxmax())
        .rename("main_type")
    )

    nodes = (
        avg_pos
        .join(n_actions)
        .join(dominant_type)
    )

    edges = {}

    for i in range(len(dm_xi) - 1):

        row = dm_xi.iloc[i]
        nxt = dm_xi.iloc[i + 1]

        if row["playerName"] != nxt["playerName"]:

            key = tuple(
                sorted([
                    row["playerName"],
                    nxt["playerName"]
                ])
            )

            edges[key] = edges.get(key, 0) + 1

    return nodes, edges


# ============================================================
# UI: LOAD FILE
# ============================================================

if "events_df" not in st.session_state:

    up = st.file_uploader(
        "Upload event-level data (Events_EPL.parquet)",
        type=["parquet"]
    )

    if up is None:

        st.info(
            "⬆️ Upload the events parquet file to unlock "
            "gameweek analysis."
        )

        st.stop()

    st.session_state.events_df = load_events(up)


events = st.session_state.events_df

# Build fresh summary (clear stale cache)
summary = build_match_summary(events)

if summary.empty:

    st.warning("No match-level data available.")
    st.stop()

# Validate Match_No
if "Match_No" not in summary.columns:

    st.error("Match_No column is missing.")

    st.write(
        "Available columns:",
        summary.columns.tolist()
    )

    st.stop()


# ============================================================
# TEAM SELECTION
# ============================================================

teams = sorted(
    summary["team"].dropna().unique().tolist()
)

if not teams:

    st.warning("No teams found in the uploaded data.")
    st.stop()

team = st.selectbox(
    "Team",
    teams
)

team_summary = (
    summary[summary["team"] == team]
    .sort_values("Match_No")
    .reset_index(drop=True)
)

if team_summary.empty:

    st.warning("No matches available for this team.")
    st.stop()


# ============================================================
# SECTION 1: MATCH-BY-MATCH TREND
# ============================================================

st.subheader(
    f"📈 {team} — Match-by-match trend"
)

TREND_METRICS = [
    "Field_Tilt_%",
    "PPDA",
    "Shots",
    "Shots_On_Target",
    "Goals",
    "High_Turnovers",
    "Passes_Completed",
    "Pass_Accuracy_%",
    "Shot_Ending_Sequences",
    "Goal_Ending_Sequences"
]

TREND_METRICS = [
    m for m in TREND_METRICS
    if m in team_summary.columns
    and team_summary[m].notna().any()
]

if not TREND_METRICS:

    st.warning("No trend metrics available.")

    st.stop()

metric = st.selectbox(
    "Metric",
    TREND_METRICS
)

hover = team_summary.apply(
    lambda r: f"{r['Opponent']} ({r['Venue']})",
    axis=1
)

fig = go.Figure()

fig.add_trace(
    go.Scatter(
        x=team_summary["Match_No"],
        y=team_summary[metric],
        mode="lines+markers",
        text=hover,
        hovertemplate=(
            "MD %{x} vs %{text}<br>" +
            metric +
            ": %{y}<extra></extra>"
        ),
        line=dict(width=2)
    )
)

fig.add_hline(
    y=team_summary[metric].mean(),
    line_dash="dash",
    line_color="yellow",
    annotation_text="Season avg",
    annotation_position="top left"
)

fig.update_layout(
    title=f"{metric} across the season",
    xaxis_title="Match number (chronological)",
    yaxis_title=metric,
    height=450
)

st.plotly_chart(
    fig,
    use_container_width=True
)


# ============================================================
# MATCH-BY-MATCH TABLE
# ============================================================

with st.expander("📋 Match-by-match table"):

    st.dataframe(
        team_summary[
            ["Match_No", "Opponent", "Venue"] +
            TREND_METRICS
        ],
        use_container_width=True,
        hide_index=True
    )


st.markdown("---")


# ============================================================
# SECTION 2: PASSING + DEFENSIVE NETWORK
# ============================================================

st.subheader(
    "🕸️ Passing Network & Defensive Network — single match"
)

match_options = team_summary.apply(
    lambda r: (
        f"MD {int(r['Match_No'])}: "
        f"vs {r['Opponent']} ({r['Venue']})"
    ),
    axis=1
).tolist()

match_lookup = dict(
    zip(
        match_options,
        team_summary["game_id"].tolist()
    )
)

chosen_match_label = st.selectbox(
    "Select match",
    match_options,
    index=len(match_options) - 1
)

chosen_game_id = match_lookup[chosen_match_label]

col1, col2 = st.columns(2)


# ============================================================
# PASSING NETWORK VISUALIZATION
# ============================================================

with col1:

    nodes, edges = passing_network(
        events,
        chosen_game_id,
        team
    )

    pfig = empty_pitch_figure(
        title=f"Passing Network — {chosen_match_label}"
    )

    if edges:

        max_w = max(edges.values())

        for (p1, p2), count in edges.items():

            if p1 not in nodes.index or p2 not in nodes.index:
                continue

            x1, y1 = nodes.loc[p1, ["x", "y"]]
            x2, y2 = nodes.loc[p2, ["x", "y"]]

            pfig.add_trace(
                go.Scatter(
                    x=[x1, x2],
                    y=[y1, y2],
                    mode="lines",
                    line=dict(
                        width=1 + 6 * (count / max_w),
                        color="rgba(0,212,255,0.45)"
                    ),
                    hoverinfo="skip",
                    showlegend=False
                )
            )

    if not nodes.empty:

        pfig.add_trace(
            go.Scatter(
                x=nodes["x"],
                y=nodes["y"],
                mode="markers+text",
                marker=dict(
                    size=(
                        nodes["touches"] /
                        nodes["touches"].max() * 35 + 15
                    ),
                    color="#FF4F9A",
                    line=dict(
                        width=1.5,
                        color="white"
                    )
                ),
                text=[
                    n.split()[-1]
                    for n in nodes.index
                ],
                textposition="top center",
                textfont=dict(
                    color="white",
                    size=10
                ),
                customdata=nodes.index,
                hovertemplate="%{customdata}<extra></extra>",
                showlegend=False
            )
        )

    else:

        pfig.add_annotation(
            text="No passing data for this match",
            showarrow=False,
            x=50,
            y=50,
            font=dict(color="white")
        )

    st.plotly_chart(
        pfig,
        use_container_width=True
    )

    st.caption(
        "Node size = touches · Line width = pass frequency "
        "between the pair · Starting XI only"
    )


# ============================================================
# DEFENSIVE NETWORK VISUALIZATION
# ============================================================

with col2:

    dnodes, dedges = defensive_network(
        events,
        chosen_game_id,
        team
    )

    dfig = empty_pitch_figure(
        title=f"Defensive Network — {chosen_match_label}"
    )

    if dedges:

        max_w = max(dedges.values())

        for (p1, p2), count in dedges.items():

            if p1 not in dnodes.index or p2 not in dnodes.index:
                continue

            x1, y1 = dnodes.loc[p1, ["x", "y"]]
            x2, y2 = dnodes.loc[p2, ["x", "y"]]

            dfig.add_trace(
                go.Scatter(
                    x=[x1, x2],
                    y=[y1, y2],
                    mode="lines",
                    line=dict(
                        width=1 + 6 * (count / max_w),
                        color="rgba(255,209,102,0.45)"
                    ),
                    hoverinfo="skip",
                    showlegend=False
                )
            )

    if not dnodes.empty:

        type_color_map = {
            "Tackle": "#00D4FF",
            "Interception": "#FFD166",
            "Clearance": "#FF4F9A",
            "Aerial": "#7CFC00",
            "BallRecovery": "#B08CFF"
        }

        node_colors = (
            dnodes["main_type"]
            .map(type_color_map)
            .fillna("#CCCCCC")
        )

        dfig.add_trace(
            go.Scatter(
                x=dnodes["x"],
                y=dnodes["y"],
                mode="markers+text",
                marker=dict(
                    size=(
                        dnodes["n_actions"] /
                        dnodes["n_actions"].max() * 35 + 15
                    ),
                    color=node_colors,
                    line=dict(
                        width=1.5,
                        color="white"
                    )
                ),
                text=[
                    n.split()[-1]
                    for n in dnodes.index
                ],
                textposition="top center",
                textfont=dict(
                    color="white",
                    size=10
                ),
                customdata=list(
                    zip(
                        dnodes.index,
                        dnodes["n_actions"],
                        dnodes["main_type"]
                    )
                ),
                hovertemplate=(
                    "%{customdata[0]}<br>"
                    "%{customdata[1]} actions · "
                    "mostly %{customdata[2]}"
                    "<extra></extra>"
                ),
                showlegend=False
            )
        )

    else:

        dfig.add_annotation(
            text="No defensive events for this match",
            showarrow=False,
            x=50,
            y=50,
            font=dict(color="white")
        )

    st.plotly_chart(
        dfig,
        use_container_width=True
    )

    st.caption(
        "Node size = defensive actions · "
        "Node color = player's most common action type · "
        "Line width = consecutive defensive actions · "
        "Starting XI only"
    )
