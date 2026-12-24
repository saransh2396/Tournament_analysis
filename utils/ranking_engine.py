
import pandas as pd
import numpy as np


# ======================================================
# 1. RANKING CONFIGURATION
# ======================================================

RANKING_WEIGHTS = {

    "Chance Creator": {
        "xA": 0.20,
        "SCA": 0.20,
        "Key_Passes": 0.15,
        "PPA": 0.15,
        "Prog_passes": 0.10,
        "GCA": 0.10,
        "Progressive_Carries": 0.05,
        "Assisted_Shots": 0.05
    },

    "Ball Progressor": {
        "Prog_passes": 0.25,
        "Progressive_Carries": 0.20,
        "Progressive_FT_Entries": 0.20,
        "Progressive_Passes_Within_FT": 0.15,
        "Final_Third_Entries": 0.10,
        "PPA": 0.10
    },

    "Attacking Threat": {
        "Shot_Att": 0.15,
        "SOT": 0.15,
        "xG": 0.25,
        "xT": 0.15,
        "GCA": 0.10,
        "Assisted_Shots": 0.10,
        "Goals": 0.10
    },

    "Defensive Contributor": {
        "Tackle_succ": 0.25,
        "Interception_succ": 0.20,
        "Clearance_succ": 0.10,
        "BallRecovery_succ": 0.20,
        "Aerial_succ": 0.15,
        "High_Turnovers": 0.10
    },

    "Ball Retention": {
        "Passes": 0.25,
        "BallTouch_succ": 0.20,
        "TakeOn_succ": 0.10,
        "Progressive_Passes": 0.15,
        "BallRecovery_succ": 0.10,
        "SCA_per100Pass": 0.10,
        "GCA_per100Pass": 0.10
    }
}


# ======================================================
# 2. PER 90 CALCULATION
# ======================================================

def calculate_per90(df, metrics, minutes_col="Minutes"):

    df = df.copy()

    for metric in metrics:

        if metric not in df.columns:
            continue

        df[f"{metric}_per90"] = np.where(
            df[minutes_col] > 0,
            (df[metric] / df[minutes_col]) * 90,
            np.nan
        )

    return df


# ======================================================
# 3. PERCENTILE NORMALIZATION
# ======================================================

def calculate_percentiles(df, metrics, suffix="_per90"):

    df = df.copy()

    for metric in metrics:

        col = f"{metric}{suffix}"

        if col not in df.columns:
            continue

        df[f"{metric}_percentile"] = (
            df[col].rank(
                pct=True,
                method="average"
            ) * 100
        )

    return df


# ======================================================
# 4. COMPOSITE SCORE
# ======================================================

def calculate_composite_score(
    df,
    weights,
    use_per90=True
):

    df = df.copy()

    score = pd.Series(
        0.0,
        index=df.index
    )

    total_weight = 0

    for metric, weight in weights.items():

        percentile_col = f"{metric}_percentile"

        if percentile_col not in df.columns:
            continue

        score += (
            df[percentile_col].fillna(0) * weight
        )

        total_weight += weight

    if total_weight == 0:

        df["Composite_Score"] = np.nan

    else:

        df["Composite_Score"] = (
            score / total_weight
        )

    return df


# ======================================================
# 5. COMPLETE RANKING PIPELINE
# ======================================================

def generate_player_rankings(
    df,
    category="Chance Creator",
    minutes_col="Minutes",
    use_per90=True,
    min_minutes=450
):

    df = df.copy()

    if category not in RANKING_WEIGHTS:

        raise ValueError(
            f"Unknown ranking category: {category}"
        )

    weights = RANKING_WEIGHTS[category]

    # Filter players
    df = df[
        df[minutes_col] >= min_minutes
    ].copy()

    # Calculate per90
    if use_per90:

        df = calculate_per90(
            df,
            list(weights.keys()),
            minutes_col
        )

        suffix = "_per90"

    else:

        suffix = ""

    # Calculate percentiles
    df = calculate_percentiles(
        df,
        list(weights.keys()),
        suffix=suffix
    )

    # Composite score
    df = calculate_composite_score(
        df,
        weights,
        use_per90=use_per90
    )

    # Rank players
    df["Rank"] = (
        df["Composite_Score"]
        .rank(
            ascending=False,
            method="min"
        )
    )

    df = df.sort_values(
        "Composite_Score",
        ascending=False
    ).reset_index(drop=True)

    return df
