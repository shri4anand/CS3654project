"Outlier detection: IQR, z-score, Isolation Forest, Local Outlier Factor."
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler

UTLIER_COLS = ["lead_time", "adr", "total_nights", "total_guests", "days_in_waiting_list"]
SEED = 5764

def iqr_flags(df, cols=OUTLIER_COLS, k=1.5):
    flags = pd.DataFrame(index=df.index)
    for c in cols:
        q1, q3 = df[c].quantile([0.25, 0.75])
        iqr = q3 - q1
        flags[c] = (df[c] < q1 - k * iqr) | (df[c] > q3 + k * iqr)
    return flags

def zscore_flags(df, cols=OUTLIER_COLS, thresh=3.0):
    z = (df[cols] - df[cols].mean()) / df[cols].std(ddof=0)
    return z.abs() > thresh

def multivariate_flags(df, cols=OUTLIER_COLS, contamination=0.01, lof_sample=20000):
    X = StandardScaler().fit_transform(df[cols])
    iso = IsolationForest(contamination=contamination, random_state=SEED, n_jobs=-1).fit_predict(X) == -1

    # LOF is O(n^2)-ish; run it on a sample and report the rate
    rng = np.random.default_rng(SEED)
    idx = rng.choice(len(X), size=min(lof_sample, len(X)), replace=False)
    lof_s = LocalOutlierFactor(n_neighbors=35, contamination=contamination).fit_predict(X[idx]) == -1
    lof = pd.Series(np.nan, index=df.index)
    lof.iloc[idx] = lof_s.astype(float)
    return pd.Series(iso, index=df.index), lof

def detect(df, target="is_canceled"):
    """Run all methods. Returns (summary dict, per-row flag frame)."""
    iqr = iqr_flags(df)
    z = zscore_flags(df)
    iso, lof = multivariate_flags(df)

    flags = pd.DataFrame({
        "iqr_any": iqr.any(axis=1),
        "z_any": z.any(axis=1),
        "isolation_forest": iso,
        "lof": lof,
    }, index=df.index)

    base_rate = df[target].mean()
    summary = {
        "per_column": {
            c: {"iqr": int(iqr[c].sum()), "zscore": int(z[c].sum())} for c in OUTLIER_COLS
        },
        "methods": {},
        "overall_cancel_rate": round(float(base_rate), 4),
    }
    for m in flags.columns:
        f = flags[m].dropna().astype(bool)
        n = int(f.sum())
        summary["methods"][m] = {
            "flagged": n,
            "pct": round(100 * n / len(f), 2),
            "evaluated_rows": int(len(f)),
            # are flagged rows disproportionately canceled?
            "cancel_rate_flagged": round(float(df.loc[f[f].index, target].mean()), 4) if n else None,
        }
    return summary, flags

# extreme-but-plausible values get log-transformed instead of removed
LOG_COLS = ["lead_time", "adr", "total_nights", "days_in_waiting_list",
            "previous_cancellations", "previous_bookings_not_canceled", "booking_changes"]