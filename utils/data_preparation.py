
import pandas as pd


def validate_player_data(df):

    required_cols = [
        "Player",
        "Team",
        "Minutes"
    ]

    missing = [
        col for col in required_cols
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing player columns: {missing}"
        )

    return df


def validate_events_data(df):

    required_cols = [
        "type",
        "outcomeType",
        "x",
        "y",
        "endX",
        "endY",
        "playerName",
        "team"
    ]

    missing = [
        col for col in required_cols
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing event columns: {missing}"
        )

    return df


def clean_player_data(df):

    df = df.copy()

    df = df.loc[
        :,
        ~df.columns.str.contains("^Unnamed")
    ]

    df["Minutes"] = pd.to_numeric(
        df["Minutes"],
        errors="coerce"
    )

    df = df.dropna(
        subset=["Player", "Team", "Minutes"]
    )

    return df


def clean_events_data(df):

    df = df.copy()

    numeric_cols = [
        "x",
        "y",
        "endX",
        "endY",
        "minute",
        "second",
        "pass_length"
    ]

    for col in numeric_cols:

        if col in df.columns:

            df[col] = pd.to_numeric(
                df[col],
                errors="coerce"
            )

    return df
