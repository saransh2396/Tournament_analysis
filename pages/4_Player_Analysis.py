
import streamlit as st
import pandas as pd
import plotly.express as px

from utils.data_preparation import (
    validate_player_data,
    validate_events_data,
    clean_player_data,
    clean_events_data
)

from utils.player_metrics import engineer_player_metrics

from utils.ranking_engine import generate_player_rankings


# ============================================================
# GOALKEEPER DETECTION
# ============================================================

GK_SPECIALIST_EVENTS = [
    "keeper pick-up",
    "claim",
    "keeper sweeper",
    "punch",
    "smother",
    "cross not claimed"
]


def identify_goalkeepers(events):

    required_cols = ["playerName", "team", "type"]

    if not all(col in events.columns for col in required_cols):
        return set()

    event_df = events[required_cols].copy()

    event_df["type"] = (
        event_df["type"]
        .astype(str)
        .str.strip()
        .str.lower()
    )

    event_df = event_df.dropna(
        subset=["playerName", "team"]
    )

    # Only goalkeeper-specific actions
    gk_events = event_df[
        event_df["type"].isin(GK_SPECIALIST_EVENTS)
    ].copy()

    if gk_events.empty:
        return set()

    # Total specialist goalkeeper actions
    gk_counts = (
        gk_events.groupby(
            ["playerName", "team"]
        )
        .size()
        .rename("Specialist_GK_Events")
        .reset_index()
    )

    # Keeper pick-up count
    pickup_counts = (
        gk_events[
            gk_events["type"] == "keeper pick-up"
        ]
        .groupby(["playerName", "team"])
        .size()
        .rename("Keeper_Pickups")
        .reset_index()
    )

    gk_counts = gk_counts.merge(
        pickup_counts,
        on=["playerName", "team"],
        how="left"
    )

    gk_counts["Keeper_Pickups"] = (
        gk_counts["Keeper_Pickups"].fillna(0)
    )

    # Goalkeeper identification threshold
    goalkeepers = gk_counts[
        (gk_counts["Keeper_Pickups"] >= 5) |
        (gk_counts["Specialist_GK_Events"] >= 10)
    ]

    goalkeeper_keys = set(
        zip(
            goalkeepers["playerName"].astype(str).str.strip(),
            goalkeepers["team"].astype(str).str.strip()
        )
    )

    return goalkeeper_keys


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.title("Player Analysis Dashboard")


# ============================================================
# 1. DATA UPLOAD
# ============================================================

st.subheader("Upload Datasets")

col1, col2 = st.columns(2)

with col1:
    player_file = st.file_uploader(
        "Upload Player Statistics CSV",
        type=["csv"],
        key="player_csv"
    )

with col2:
    events_file = st.file_uploader(
        "Upload Events Dataset",
        type=["parquet"],
        key="events_parquet"
    )


if player_file is None:
    st.info("Upload player statistics CSV to continue.")
    st.stop()


# ============================================================
# 2. LOAD AND CLEAN PLAYER DATA
# ============================================================

try:

    df = pd.read_csv(player_file)

    validate_player_data(df)

    df = clean_player_data(df)

except Exception as e:

    st.error(f"Player data error: {e}")
    st.stop()


# Convert player metrics to numeric
for col in df.columns:

    if col not in ["Player", "Team"]:

        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )


# ============================================================
# 3. LOAD EVENTS AND ENGINEER ADDITIONAL METRICS
# ============================================================

goalkeeper_keys = set()
gk_detection_available = False

if events_file is not None:

    try:

        events = pd.read_parquet(events_file)

        validate_events_data(events)

        events = clean_events_data(events)

        # Identify goalkeepers from specialist events
        goalkeeper_keys = identify_goalkeepers(events)

        gk_detection_available = True

        st.success(
            f"Event metrics integrated. "
            f"Detected {len(goalkeeper_keys)} goalkeepers."
        )

        player_metrics = engineer_player_metrics(events)

        df = df.merge(
            player_metrics,
            left_on=["Player", "Team"],
            right_on=["playerName", "team"],
            how="left"
        )

        df.drop(
            columns=["playerName", "team"],
            inplace=True
        )

    except Exception as e:

        st.error(f"Event processing error: {e}")
        st.stop()

else:

    st.info(
        "Upload Events Parquet to enable additional "
        "event-derived player metrics and goalkeeper detection."
    )


# Fill missing event-derived metrics
event_metric_cols = [
    "Progressive_Passes",
    "Final_Third_Entries",
    "Progressive_FT_Entries",
    "Progressive_Passes_Within_FT",
    "Penalty_Area_Passes",
    "Successful_Passes",
    "Key_Passes",
    "Assists"
]

for col in event_metric_cols:

    if col in df.columns:
        df[col] = df[col].fillna(0)


# ============================================================
# 4. AVAILABLE METRICS
# ============================================================

BASE_COLS = [
    "Shot_Att",
    "SOT",
    "Passes in final 3rd",
    "PPA",
    "Progressive_Carries",
    "Prog_passes",
    "PrgR",
    "SCA",
    "GCA",
    "xT",
    "High_Turnovers",
    "Assisted_Shots",
    "Interception_succ",
    "Clearance_succ",
    "Aerial_succ",
    "BallTouch_succ",
    "BallRecovery_succ",
    "Tackle_succ",
    "TakeOn_succ",
    "GCA_per_SCA",
    "SCA_per100Pass",
    "GCA_per100Pass"
]

NEW_COLS = [
    "Progressive_Passes",
    "Final_Third_Entries",
    "Progressive_FT_Entries",
    "Progressive_Passes_Within_FT",
    "Penalty_Area_Passes",
    "Successful_Passes",
    "Key_Passes",
    "Assists"
]

COLS = [
    col for col in BASE_COLS + NEW_COLS
    if col in df.columns
]

if not COLS:
    st.error("No usable player metrics found.")
    st.stop()


# ============================================================
# 5. PLAYER FILTERS
# ============================================================

st.subheader("Player Filters")

# Goalkeeper exclusion toggle
exclude_goalkeepers = st.toggle(
    "Exclude Goalkeepers (GK)",
    value=True,
    disabled=not gk_detection_available,
    help=(
        "Excludes players identified through "
        "goalkeeper-specific events in the Events Parquet."
    )
)

if not gk_detection_available:
    st.caption(
        "Goalkeeper filtering is unavailable without Events Parquet."
    )

elif exclude_goalkeepers:

    original_count = len(df)

    player_team_keys = list(
        zip(
            df["Player"].astype(str).str.strip(),
            df["Team"].astype(str).str.strip()
        )
    )

    df = df.loc[
        [
            key not in goalkeeper_keys
            for key in player_team_keys
        ]
    ].copy()

    excluded_count = original_count - len(df)

    st.caption(
        f"Excluded {excluded_count} goalkeepers from player rankings."
    )


# Minimum minutes filter
min_minutes_available = int(df["Minutes"].min())
max_minutes_available = int(df["Minutes"].max())

default_minutes = min(
    max(450, min_minutes_available),
    max_minutes_available
)

min_minutes = st.slider(
    "Minimum Minutes Played",
    min_value=min_minutes_available,
    max_value=max_minutes_available,
    value=default_minutes
)

df_filtered = df[
    df["Minutes"] >= min_minutes
].copy()

if df_filtered.empty:
    st.warning("No players match the selected filters.")
    st.stop()


# ============================================================
# 6. PER 90 CALCULATION
# ============================================================

per90 = st.toggle(
    "Convert to Per90 Stats",
    value=True
)

if per90:

    for col in COLS:

        df_filtered[f"{col}_per90"] = (
            df_filtered[col] /
            df_filtered["Minutes"]
        ) * 90


# ============================================================
# 7. RANKING CONFIGURATION
# ============================================================

st.markdown("---")

st.subheader("Player Rankings")

ranking_mode = st.radio(
    "Ranking Method",
    [
        "Individual Metric",
        "Composite Role Ranking"
    ],
    horizontal=True
)


# ============================================================
# 8. INDIVIDUAL METRIC RANKING
# ============================================================

if ranking_mode == "Individual Metric":

    metric = st.selectbox(
        "Select Metric",
        COLS
    )

    selected_metric = (
        f"{metric}_per90"
        if per90 else metric
    )

    df_rank = df_filtered.dropna(
        subset=[selected_metric]
    ).sort_values(
        selected_metric,
        ascending=False
    ).reset_index(drop=True)

    df_rank["Rank"] = (
        df_rank[selected_metric]
        .rank(
            ascending=False,
            method="min"
        )
    )

    display_metric = selected_metric


# ============================================================
# 9. COMPOSITE ROLE RANKING
# ============================================================

else:

    category = st.selectbox(
        "Select Player Role",
        [
            "Chance Creator",
            "Ball Progressor",
            "Attacking Threat",
            "Defensive Contributor",
            "Ball Retention"
        ]
    )

    try:

        df_rank = generate_player_rankings(
            df_filtered,
            category=category,
            min_minutes=0,
            use_per90=per90
        )

        df_rank = df_rank.dropna(
            subset=["Composite_Score"]
        )

        display_metric = "Composite_Score"

    except Exception as e:

        st.error(f"Ranking error: {e}")
        st.stop()


# ============================================================
# 10. DISPLAY PLAYER RANKINGS
# ============================================================

st.markdown("### Ranking Table")

if ranking_mode == "Composite Role Ranking":

    display_cols = [
        "Rank",
        "Player",
        "Team",
        "Minutes",
        "Composite_Score"
    ]

else:

    display_cols = [
        "Rank",
        "Player",
        "Team",
        "Minutes",
        display_metric
    ]


st.dataframe(
    df_rank[display_cols],
    use_container_width=True,
    hide_index=True
)


# ============================================================
# 11. TEAM CONTRIBUTION
# ============================================================

st.markdown("---")

st.subheader("Team Contribution")

team = st.selectbox(
    "Select Team",
    sorted(df_rank["Team"].dropna().unique())
)

df_team = df_rank[
    df_rank["Team"] == team
].sort_values(
    display_metric,
    ascending=False
)

fig_team = px.bar(
    df_team.head(10),
    x="Player",
    y=display_metric,
    text=display_metric,
    title=f"{team} - Top Contributors"
)

fig_team.update_layout(
    xaxis_tickangle=-45,
    showlegend=False
)

st.plotly_chart(
    fig_team,
    use_container_width=True
)
