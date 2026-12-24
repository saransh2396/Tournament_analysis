
import pandas as pd
import numpy as np


def engineer_player_metrics(events):
    """
    Engineer player-level metrics from event-level football data.

    Parameters
    ----------
    events : pd.DataFrame
        Event-level dataset uploaded through Streamlit.

    Returns
    -------
    pd.DataFrame
        Player-level aggregated metrics.
    """

    df = events.copy()

    # --------------------------------------------------
    # 1. DATA PREPARATION
    # --------------------------------------------------

    required_cols = [
        "type",
        "outcomeType",
        "playerName",
        "team",
        "x",
        "y",
        "endX",
        "endY"
    ]

    missing = [
        col for col in required_cols
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required event columns: {missing}"
        )

    numeric_cols = [
        "x", "y", "endX", "endY",
        "keyPass", "assist"
    ]

    for col in numeric_cols:

        if col in df.columns:

            df[col] = pd.to_numeric(
                df[col],
                errors="coerce"
            )

    # Standardize event labels
    df["type"] = df["type"].astype(str).str.strip()

    df["outcomeType"] = (
        df["outcomeType"].astype(str).str.strip()
    )

    successful = (
        df["outcomeType"].str.lower() == "successful"
    )

    # --------------------------------------------------
    # 2. PASS METRICS
    # --------------------------------------------------

    passes = df[
        (df["type"].str.lower() == "pass") &
        successful
    ].copy()

    # Positive X progression assumption:
    # Requires coordinates normalized to attacking direction.

    passes["progression"] = (
        passes["endX"] - passes["x"]
    )

    passes["is_progressive_pass"] = (
        passes["progression"] >= 10
    )

    # Final third boundary
    FINAL_THIRD_X = 66.67

    passes["is_final_third_entry"] = (
        (passes["x"] < FINAL_THIRD_X) &
        (passes["endX"] >= FINAL_THIRD_X)
    )

    passes["is_progressive_ft_entry"] = (
        passes["is_final_third_entry"] &
        passes["is_progressive_pass"]
    )

    passes["is_progressive_within_ft"] = (
        (passes["x"] >= FINAL_THIRD_X) &
        (passes["endX"] >= FINAL_THIRD_X) &
        passes["is_progressive_pass"]
    )

    # --------------------------------------------------
    # 3. PENALTY AREA ENTRIES
    # --------------------------------------------------

    # Approximate 100x100 pitch coordinates.
    # Central penalty area: Y between 21.1 and 78.9.

    passes["is_penalty_area_entry"] = (
        (passes["x"] < 83.33) &
        (passes["endX"] >= 83.33) &
        passes["endY"].between(21.1, 78.9)
    )

    # --------------------------------------------------
    # 4. AGGREGATE PASS METRICS
    # --------------------------------------------------

    pass_metrics = passes.groupby(
        ["playerName", "team"]
    ).agg(
        Progressive_Passes=(
            "is_progressive_pass", "sum"
        ),

        Final_Third_Entries=(
            "is_final_third_entry", "sum"
        ),

        Progressive_FT_Entries=(
            "is_progressive_ft_entry", "sum"
        ),

        Progressive_Passes_Within_FT=(
            "is_progressive_within_ft", "sum"
        ),

        Penalty_Area_Passes=(
            "is_penalty_area_entry", "sum"
        ),

        Successful_Passes=(
            "type", "count"
        )
    )

    # --------------------------------------------------
    # 5. DIRECT CHANCE CREATION METRICS
    # --------------------------------------------------

    direct_metrics = df.groupby(
        ["playerName", "team"]
    ).agg(
        Key_Passes=("keyPass", "sum"),

        Assists=("assist", "sum")
    )

    # --------------------------------------------------
    # 6. COMBINE PLAYER METRICS
    # --------------------------------------------------

    player_metrics = direct_metrics.join(
        pass_metrics,
        how="outer"
    )

    player_metrics = player_metrics.fillna(0)

    # --------------------------------------------------
    # 7. INTEGER METRICS
    # --------------------------------------------------

    count_cols = player_metrics.columns

    player_metrics[count_cols] = (
        player_metrics[count_cols].round(0)
    )

    return player_metrics.reset_index()
