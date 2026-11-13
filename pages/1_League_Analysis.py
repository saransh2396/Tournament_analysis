
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


# ============================================================
# PAGE TITLE & DATA
# ============================================================

st.title("League Analysis")

if "df" not in st.session_state:
    st.warning("⚠️ Please upload data from Home page")
    st.stop()

df = st.session_state.df.copy()

# Clean columns
df = df.loc[:, ~df.columns.str.contains("^Unnamed")]

# Convert numeric columns
for col in df.columns:
    if col != "Team":
        df[col] = pd.to_numeric(df[col], errors="coerce")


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
PRESS_COLS = [
    # Pressing activity
    "Pressure_Event",
    "Pressure_in_Opp_Final_Third",
    "High_Turnovers",
    "Possession_Loss",
    "Regain_Event",
    "Press_Recovery",

    # Counter-pressing
    "Loss_Recovered_5s_Opp_Half",

    # Regain quality and progression
    "Time_to_First_Pressure",
    "Regain_First_Pass_Forward_m",
    "Territory_Gain_10s_m",
    "Regain_To_Shot_s",

    # Pressing efficiency
    "PPDA",
    "SPR_%",
    "P_FT_per_100_Opp_Passes",
    "Press_Intensity",
    "Seq_Disruption_Rate",

    # Attacking outcomes
    "HT_Shot_Conversion_%",
    "HT_Goal_Conversion_%"
]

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
    "Pressing",
    "Low Block",
    "Possession Chains",
    "Rolling PPDA"
])


# ============================================================
# COMMON PLOT FUNCTION
# ============================================================

def plot(metric, source_df=df):

    if metric not in source_df.columns:
        return

    # Lower values are better for selected metrics
    ascending = metric in LOWER_BETTER

    df_sorted = source_df.sort_values(
        metric,
        ascending=ascending
    )

    fig = px.bar(
        df_sorted,
        x="Team",
        y=metric,
        category_orders={
            "Team": df_sorted["Team"].tolist()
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
        use_container_width=True
    )


# ============================================================
# TAB 1: ATTACK
# ============================================================

with tabs[0]:

    st.subheader("⚽ Attacking Analysis")

    for m in ATTACK_COLS:

        if m in df.columns:
            plot(m)


# ============================================================
# TAB 2: STYLE
# ============================================================

with tabs[1]:

    st.subheader("🎯 Playing Style Analysis")

    for m in STYLE_COLS:

        if m in df.columns:
            plot(m)


# ============================================================
# TAB 3: PRESSING & COUNTER-PRESSING
# ============================================================

with tabs[2]:

    st.subheader("⚡ Pressing & Counter-Pressing Analysis")

    pressing_categories = {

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

    for category, metrics in pressing_categories.items():

        available_metrics = [
            m for m in metrics
            if m in df.columns
        ]

        if available_metrics:

            st.markdown(f"### {category}")

            for m in available_metrics:
                plot(m)


# ============================================================
# HELPER: LOAD EXTRA CSV
# ============================================================

def load_extra_csv(
    session_key: str,
    label: str,
    uploader_key: str
) -> pd.DataFrame | None:

    if session_key not in st.session_state:

        file = st.file_uploader(
            f"Upload {label}",
            type=["csv"],
            key=uploader_key
        )

        if file is None:

            st.info(
                f"⬆️ Upload **{label}** to see this tab."
            )

            return None

        loaded = pd.read_csv(file)

        loaded = loaded.loc[
            :,
            ~loaded.columns.str.contains("^Unnamed")
        ]

        st.session_state[session_key] = loaded

    data = st.session_state[session_key].copy()

    for c in data.columns:

        if c not in (
            "Team",
            "Block_Style",
            "window_label"
        ):

            data[c] = pd.to_numeric(
                data[c],
                errors="coerce"
            )

    return data


# ============================================================
# TAB 4: LOW BLOCK INDEX
# ============================================================

with tabs[3]:

    st.subheader("🧱 Low Block Index")

    lbi = load_extra_csv(
        "lbi_df",
        "LowBlockIndex_La_Liga.csv",
        "lbi_uploader"
    )

    if lbi is not None:

        LBI_METRICS_LOWER_BETTER = []

        lbi_metrics = [
            "Low_Block_Index",
            "Avg_Def_Action_X",
            "Def_Actions_Def3rd_Pct",
            "Def_Actions_Mid3rd_Pct",
            "Def_Actions_Att3rd_Pct",
            "Def_Actions_Own_Half_Pct"
        ]

        lbi_metrics = [
            m for m in lbi_metrics
            if m in lbi.columns
        ]

        if lbi_metrics:

            c1, c2 = st.columns([2, 1])

            with c1:

                metric = st.selectbox(
                    "Metric",
                    lbi_metrics,
                    key="lbi_metric"
                )

            with c2:

                if "Block_Style" in lbi.columns:

                    styles = sorted(
                        lbi["Block_Style"]
                        .dropna()
                        .unique()
                        .tolist()
                    )

                    style_filter = st.multiselect(
                        "Filter Block Style",
                        styles,
                        default=styles,
                        key="lbi_style_filter"
                    )

                    lbi = lbi[
                        lbi["Block_Style"].isin(style_filter)
                    ]

            ascending = metric in LBI_METRICS_LOWER_BETTER

            lbi_sorted = lbi.sort_values(
                metric,
                ascending=ascending
            )

            fig = px.bar(
                lbi_sorted,
                x="Team",
                y=metric,
                color=(
                    "Block_Style"
                    if "Block_Style" in lbi_sorted.columns
                    else None
                ),
                category_orders={
                    "Team": lbi_sorted["Team"].tolist()
                },
                title=metric
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            with st.expander("📋 Full table"):

                st.dataframe(
                    lbi_sorted,
                    use_container_width=True
                )

        else:

            st.warning("No Low Block metrics found in the uploaded CSV.")


# ============================================================
# TAB 5: POSSESSION CHAINS
# ============================================================

with tabs[4]:

    st.subheader("🔗 Possession Chains")

    pc = load_extra_csv(
        "pc_df",
        "PossessionChains_La_Liga.csv",
        "pc_uploader"
    )

    if pc is not None:

        chain_type = st.radio(
            "Chain type",
            [
                "Overall",
                "Counter_Attack",
                "Sustained_Buildup",
                "Transitional"
            ],
            horizontal=True,
            key="pc_chain_type"
        )

        if chain_type == "Overall":

            pc_metrics = [
                "total_possessions",
                "avg_duration_s",
                "avg_chain_xT",
                "avg_xT_per_touch"
            ]

        else:

            pc_metrics = [
                c for c in pc.columns
                if c.startswith(chain_type)
            ]

        pc_metrics = [
            m for m in pc_metrics
            if m in pc.columns
        ]

        if pc_metrics:

            metric = st.selectbox(
                "Metric",
                pc_metrics,
                key="pc_metric"
            )

            pc_sorted = pc.sort_values(
                metric,
                ascending=False
            )

            fig = px.bar(
                pc_sorted,
                x="Team",
                y=metric,
                category_orders={
                    "Team": pc_sorted["Team"].tolist()
                },
                title=metric
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        else:

            st.warning(
                "No metrics available for this possession chain type."
            )

        # Possession style mix per team
        rate_cols = [
            c for c in [
                "Counter_Attack_rate_%",
                "Sustained_Buildup_rate_%",
                "Transitional_rate_%"
            ]
            if c in pc.columns
        ]

        if rate_cols:

            st.markdown(
                "**Possession Style Mix (Share of Chains)**"
            )

            melt = pc.melt(
                id_vars="Team",
                value_vars=rate_cols,
                var_name="Chain Type",
                value_name="Rate %"
            )

            melt["Chain Type"] = (
                melt["Chain Type"]
                .str.replace("_rate_%", "", regex=False)
            )

            if "Counter_Attack_rate_%" in pc.columns:

                order = pc.sort_values(
                    "Counter_Attack_rate_%",
                    ascending=False
                )["Team"].tolist()

            else:

                order = pc["Team"].tolist()

            fig2 = px.bar(
                melt,
                x="Team",
                y="Rate %",
                color="Chain Type",
                barmode="stack",
                category_orders={
                    "Team": order
                }
            )

            st.plotly_chart(
                fig2,
                use_container_width=True
            )

        with st.expander("📋 Full table"):

            st.dataframe(
                pc,
                use_container_width=True
            )


# ============================================================
# TAB 6: ROLLING PPDA
# ============================================================

with tabs[5]:

    st.subheader("⏱️ Rolling PPDA (15-minute windows)")

    rppda = load_extra_csv(
        "rppda_df",
        "RollingPPDA_La_Liga.csv",
        "rppda_uploader"
    )

    if rppda is not None:

        required_cols = [
            "Team",
            "window_start_min",
            "window_label",
            "avg_PPDA_window"
        ]

        missing_cols = [
            c for c in required_cols
            if c not in rppda.columns
        ]

        if missing_cols:

            st.error(
                f"Missing required columns: {missing_cols}"
            )

        else:

            all_teams = sorted(
                rppda["Team"].dropna().unique().tolist()
            )

            default_teams = all_teams[:5]

            selected_teams = st.multiselect(
                "Teams to show",
                all_teams,
                default=default_teams,
                key="rppda_teams"
            )

            if not selected_teams:

                st.info("Pick at least one team.")

            else:

                plot_df = rppda[
                    rppda["Team"].isin(selected_teams)
                ].sort_values("window_start_min")

                fig = go.Figure()

                for team in selected_teams:

                    td = plot_df[
                        plot_df["Team"] == team
                    ]

                    fig.add_trace(
                        go.Scatter(
                            x=td["window_label"],
                            y=td["avg_PPDA_window"],
                            mode="lines+markers",
                            name=team
                        )
                    )

                fig.update_layout(
                    title=(
                        "Average PPDA by Match Window "
                        "(Lower = More Intense Press)"
                    ),
                    xaxis_title="Match Window",
                    yaxis_title="Average PPDA",
                    height=550
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.caption(
                    "📉 Lower PPDA = fewer opponent passes allowed "
                    "per defensive action = higher pressing intensity."
                )

            with st.expander("📋 Full table"):

                st.dataframe(
                    rppda,
                    use_container_width=True
                )
