"""Loading and cleaning for the Hotel Booking Demand dataset.

Dataset: https://www.kaggle.com/datasets/jessemostipak/hotel-booking-demand
Antonio, de Almeida & Nunes (2019), "Hotel booking demand datasets", Data in Brief.
"""

import os
import numpy as np
import pandas as pd
import kagglehub

TARGET = "is_canceled"

# record what happened to the booking after the fact -> leak the label
LEAKY_COLS = ["reservation_status", "reservation_status_date"]

# identifiers / codes, not meaningful as model features
ID_COLS = ["agent", "company"]

NUMERIC_FEATURES = [
    "lead_time", "adr", "total_nights", "total_guests", "booking_changes",
    "previous_cancellations", "previous_bookings_not_canceled",
    "days_in_waiting_list", "required_car_parking_spaces",
    "total_of_special_requests", "arrival_date_week_number",
]

BINARY_FEATURES = ["is_repeated_guest", "has_agent", "has_company", "room_changed", "has_children"]

CATEGORICAL_FEATURES = [
    "hotel", "meal", "market_segment", "distribution_channel",
    "deposit_type", "customer_type", "country_group", "arrival_month",
]

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]

def load_raw(path=None):
    """Load hotel_bookings.csv.

    Order: explicit path -> $HOTEL_DATA_PATH -> data/hotel_bookings.csv -> kagglehub download.
    """
    candidates = [path, os.environ.get("HOTEL_DATA_PATH"), "data/hotel_bookings.csv"]
    for p in candidates:
        if p and os.path.exists(p):
            return pd.read_csv(p, na_values=["NULL"])

    local = kagglehub.dataset_download("jessemostipak/hotel-booking-demand")
    return pd.read_csv(os.path.join(local, "hotel_bookings.csv"), na_values=["NULL"])

def clean(df, top_countries=10, verbose=True):
    """Clean raw data and engineer features. Returns (clean_df, report dict)."""
    report = {"raw_rows": len(df), "raw_cols": df.shape[1]}
    df = df.copy()

    report["missing_before"] = {c: int(n) for c, n in df.isna().sum().items() if n > 0}

    # missing values
    df["children"] = df["children"].fillna(0).astype(int)
    df["country"] = df["country"].fillna("Unknown")
    df["has_agent"] = df["agent"].notna().astype(int)
    df["has_company"] = df["company"].notna().astype(int)

    # exact duplicates (no booking id in the data, so many are real repeat bookings;
    # we report them but keep them, matching the original paper's treatment)
    report["duplicate_rows"] = int(df.duplicated().sum())

    # engineered features
    df["total_nights"] = df["stays_in_weekend_nights"] + df["stays_in_week_nights"]
    df["total_guests"] = df["adults"] + df["children"] + df["babies"]
    df["has_children"] = ((df["children"] + df["babies"]) > 0).astype(int)
    df["room_changed"] = (df["reserved_room_type"] != df["assigned_room_type"]).astype(int)
    df["arrival_month"] = pd.Categorical(df["arrival_date_month"], categories=MONTHS, ordered=True)
    df["arrival_date"] = pd.to_datetime(
        df["arrival_date_year"].astype(str) + "-" + df["arrival_date_month"] + "-"
        + df["arrival_date_day_of_month"].astype(str),
        format="%Y-%B-%d",
    )

    # 178 countries -> top N + Other
    top = df["country"].value_counts().head(top_countries).index
    df["country_group"] = np.where(df["country"].isin(top), df["country"], "Other")

    # clearly erroneous rows
    bad = (df["adr"] < 0) | (df["adr"] > 1000) | (df["total_guests"] == 0) | (df["total_nights"] == 0)
    report["erroneous_rows_removed"] = {
        "negative_adr": int((df["adr"] < 0).sum()),
        "adr_over_1000": int((df["adr"] > 1000).sum()),
        "zero_guests": int((df["total_guests"] == 0).sum()),
        "zero_nights": int((df["total_nights"] == 0).sum()),
        "total": int(bad.sum()),
    }
    df = df[~bad]

    # room_changed leaks the outcome (rooms are assigned at check-in), so it is kept
    # for descriptive plots only -- see MODEL_* lists below.
    df = df.drop(columns=LEAKY_COLS + ID_COLS)

    for c in CATEGORICAL_FEATURES:
        df[c] = df[c].astype(str)

    report["clean_rows"] = len(df)
    report["cancel_rate"] = round(float(df[TARGET].mean()), 4)
    if verbose:
        print(f"[clean] {report['raw_rows']} -> {report['clean_rows']} rows, "
              f"cancel rate {report['cancel_rate']:.1%}")
    return df.reset_index(drop=True), report


# features actually fed to the models (room_changed excluded: assigned room is only
# known at check-in, so it is near-perfectly tied to "not canceled")
MODEL_NUMERIC = NUMERIC_FEATURES
MODEL_BINARY = [c for c in BINARY_FEATURES if c != "room_changed"]
MODEL_CATEGORICAL = CATEGORICAL_FEATURES


def model_matrix(df, log_cols=None):
    """One-hot design matrix X and target y for modelling."""
    X = df[MODEL_NUMERIC + MODEL_BINARY + MODEL_CATEGORICAL].copy()
    for c in (log_cols or []):
        X[c] = np.log1p(X[c].clip(lower=0))
    X = pd.get_dummies(X, columns=MODEL_CATEGORICAL, drop_first=True, dtype=float)
    return X.astype(float), df[TARGET].astype(int)


        