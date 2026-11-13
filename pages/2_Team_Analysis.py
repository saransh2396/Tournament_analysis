
import streamlit as st
import pandas as pd
import plotly.express as px


# ============================================================
# PAGE TITLE & DATA
# ============================================================

st.title("⭐ Team Analysis")

if "df" not in st.session_state:
    st.warning("⚠️ Please upload data from Home page")
    st.stop()

df = st.session_state.df.copy()


# ============================================================
# CLEAN DATA
# ============================================================

df = df.loc[:, ~df.columns.str.contains("^Unnamed")]

for col in df.columns:
    if col != "Team":
        df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna(subset=["Team"])

# Handle duplicate team rows if present
if df["Team"].duplicated().any():
    st.warning(
        "Multiple rows found for some teams. "
        "Please check your uploaded team-level dataset."
    )


# ============================================================
# TEAM SELECTOR
# ============================================================

teams = sorted(df["Team"].unique().tolist())

team = st.selectbox(
    "Select Team",
    teams,
    key="team_analysis_selector"
)


# ============================================================
# METRIC GROUPS
# ============================================================

ATTACK_COLS = [
    "Shot_Att",
    "SOT",
    "Passes in final 3rd",
    "PPA",
    "Progressive_Carries",
    "Prog_passes",
    "PrgR",
    "SCA",
    "GCA"
]

STYLE_COLS = [
    "Field_tilt_%",
    "xT",
    "Shot_Ending_Passing_Sequence",
    "Goal_Ending_Passing_Sequence",
    "Buildup_Play_Sequence"
]


# Pressing and counter-pressing metrics
PRESS_CATEGORIES = {

    "Pressing Activity": [
        "Pressure_Event",
        "Pressure_in_Opp_Final_Third",
        "High_Turnovers",
        "Possession_Loss",
        "Regain_Event",
        "Press_Recovery"
    ],

    "Counter-Pressing": [
        "Loss_Recovered_5s_Opp_Half"
    ],

    "Regain Quality & Progression": [
        "Time_to_First_Pressure",
        "Regain_First_Pass_Forward_m",
        "Territory_Gain_10s_m",
        "Regain_To_Shot_s"
    ],

    "Pressing Efficiency": [
        "PPDA",
        "SPR_%",
        "P_FT_per_100_Opp_Passes",
        "Press_Intensity",
        "Seq_Disruption_Rate"
    ],

    "Attacking Outcomes": [
        "HT_Shot_Conversion_%",
        "HT_Goal_Conversion_%"
    ]
}


PRESS_COLS = [
    metric
    for metrics in PRESS_CATEGORIES.values()
    for metric in metrics
]


# Lower values are better
LOWER_BETTER = [
    "PPDA",
    "Time_to_First_Pressure",
    "Regain_To_Shot_s"
]


# ============================================================
# TABS
# ============================================================

tabs = st.tabs([
    "Attack",
    "Style",
    "Pressing"
])


# ============================================================
# PLOT FUNCTION
# ============================================================

def plot(metric):

    if metric not in df.columns:
        return

    # Check whether selected team has a valid metric value
    selected_data = df.loc[
        df["Team"] == team, metric
    ].dropna()

    if selected_data.empty:
        st.info(f"No data available for {metric} for {team}.")
        return

    # Remove rows with missing metric values
    plot_data = df.dropna(subset=[metric]).copy()

    # Ranking order
    ascending = metric in LOWER_BETTER

    df_sorted = plot_data.sort_values(
        metric,
        ascending=ascending
    ).reset_index(drop=True)

    # Highlight selected team
    df_sorted["Highlight"] = df_sorted["Team"].apply(
        lambda x: "Selected" if x == team else "Other"
    )

    # Bar chart
    fig = px.bar(
        df_sorted,
        x="Team",
        y=metric,
        color="Highlight",
        category_orders={
            "Team": df_sorted["Team"].tolist()
        },
        color_discrete_map={
            "Selected": "red",
            "Other": "lightgray"
        },
        title=metric,
        text_auto=".2f"
    )

    fig.update_layout(
        xaxis_title="Team",
        yaxis_title=metric,
        height=450,
        showlegend=False
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        key=f"{metric}_{team}"
    )

    # ========================================================
    # TEAM VALUE & RANK
    # ========================================================

    value = selected_data.iloc[0]

    rank = df_sorted[metric].rank(
        method="min",
        ascending=ascending
    )

    selected_rank = int(
        rank[df_sorted["Team"] == team].iloc[0]
    )

    total_teams = len(df_sorted)

    col1, col2 = st.columns(2)

    col1.metric(
        "Value",
        round(value, 2)
    )

    col2.metric(
        "Rank",
        f"{selected_rank} / {total_teams}"
    )

    # ========================================================
    # CONTEXT
    # ========================================================

    if metric in LOWER_BETTER:
        st.caption("📉 Lower values are better")
    else:
        st.caption("📈 Higher values are better")


# ============================================================
# TAB 1: ATTACK
# ============================================================

with tabs[0]:

    st.subheader("⚔️ Attacking Analysis")

    for m in ATTACK_COLS:

        if m in df.columns:
            plot(m)


# ============================================================
# TAB 2: STYLE
# ============================================================

with tabs[1]:

    st.subheader("🧠 Playing Style Analysis")

    for m in STYLE_COLS:

        if m in df.columns:
            plot(m)


# ============================================================
# TAB 3: PRESSING & COUNTER-PRESSING
# ============================================================

with tabs[2]:

    st.subheader("🔥 Pressing & Counter-Pressing Analysis")

    for category, metrics in PRESS_CATEGORIES.items():

        available_metrics = [
            m for m in metrics
            if m in df.columns
        ]

        if available_metrics:

            st.markdown(f"### {category}")

            for m in available_metrics:
                plot(m)
