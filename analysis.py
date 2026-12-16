"""
analysis.py - All the number crunching. Statistics used by the dashboard and summary. 

Requirements covered:
  FR-08  time-series data (weekly counts / average severity)
  FR-09  frequency counts and severity distribution
  FR-10  correlation between symptoms and context
  SR-01  trigger tags (average severity with vs without a tag)
  SR-02  compare two time windows (e.g. last 7 vs last 30 days)
  SR-04  group days into simple pattern types
  SR-05  logging consistency (% of days with an entry)
"""

import pandas as pd

CONTEXT_COLS = ["sleep_hours", "stress_level", "duration_hours"]


# Keeps only the chosen symptoms and date range.
def filter_entries(df, symptoms=None, start=None, end=None):
    """Keep only the chosen symptoms and dates (inclusive)."""
    out = df
    if symptoms:
        out = out[out["symptom"].isin(symptoms)]
    if start is not None:
        out = out[out["date"] >= pd.Timestamp(start)]
    if end is not None:
        out = out[out["date"] <= pd.Timestamp(end)]
    return out


# ---------- FR-09: descriptive statistics ----------

# One row per symptom: count, average and max severity, duration, dates.
def frequency_table(df):
    """One row per symptom: how often, how bad, how long."""
    if df.empty:
        return pd.DataFrame()
    t = df.groupby("symptom").agg(
        entries=("id", "count"),
        avg_severity=("severity", "mean"),
        max_severity=("severity", "max"),
        avg_duration_h=("duration_hours", "mean"),
        first_seen=("date", "min"),
        last_seen=("date", "max"),
    )
    t = t.sort_values("entries", ascending=False)
    num = ["avg_severity", "avg_duration_h"]
    t[num] = t[num].round(1)
    t["first_seen"] = t["first_seen"].dt.date
    t["last_seen"] = t["last_seen"].dt.date
    return t


# How many entries had each severity from 1 to 10.
def severity_distribution(df):
    """How many entries had severity 1, 2, ... 10."""
    return df["severity"].value_counts().reindex(range(1, 11), fill_value=0)


# ---------- FR-08: time series ----------

# Entries and average severity per week.
def weekly_series(df):
    """Per week (weeks start Monday): number of entries and average severity."""
    if df.empty:
        return pd.DataFrame(columns=["entries", "avg_severity"])
    weekly = df.set_index("date").resample("W-MON", label="left", closed="left").agg(
        entries=("severity", "count"), avg_severity=("severity", "mean")
    )
    return weekly


# ---------- FR-10: correlation ----------

# Pearson correlation between severity and sleep, stress and duration.
def correlation_matrix(df):
    """Pearson correlation between severity and each context column."""
    cols = ["severity"] + [c for c in CONTEXT_COLS if df[c].notna().sum() >= 3]
    if len(df) < 3 or len(cols) < 2:
        return pd.DataFrame()
    return df[cols].astype(float).corr().round(2)


# Turns a correlation number into words (weak, moderate, strong).
def describe_strength(r):
    """Turn a correlation number into words for the summary."""
    a = abs(r)
    if a < 0.1:
        return "no meaningful"
    if a < 0.3:
        return "a weak"
    if a < 0.5:
        return "a moderate"
    return "a strong"


# Lists the correlations strong enough to mention.
def notable_correlations(df, threshold=0.3):
    """List of (context_column, r) where |r| >= threshold, strongest first."""
    corr = correlation_matrix(df)
    if corr.empty:
        return []
    pairs = [(c, corr.at["severity", c]) for c in corr.columns if c != "severity"]
    pairs = [(c, r) for c, r in pairs if pd.notna(r) and abs(r) >= threshold]
    return sorted(pairs, key=lambda p: -abs(p[1]))


# ---------- SR-01: trigger tags ----------

# For each trigger tag: count and average severity with and without it.
def trigger_table(df):
    """For each tag: count, and average severity with the tag vs without it."""
    tags = (
        df["triggers"].fillna("").str.split(",").explode().str.strip().str.lower()
    )
    tags = tags[tags != ""]
    rows = []
    for tag in sorted(tags.unique()):
        has = df["triggers"].fillna("").str.lower().str.contains(rf"\b{tag}\b", regex=True)
        rows.append({
            "trigger": tag,
            "entries": int(has.sum()),
            "avg_severity_with": round(df.loc[has, "severity"].mean(), 1),
            "avg_severity_without": round(df.loc[~has, "severity"].mean(), 1) if (~has).any() else None,
        })
    return pd.DataFrame(rows).sort_values("entries", ascending=False) if rows else pd.DataFrame()


# ---------- SR-02: compare time windows ----------

# Statistics for the last N days.
def window_stats(df, days, as_of):
    """Stats for the `days` days ending on `as_of`."""
    start = pd.Timestamp(as_of) - pd.Timedelta(days=days - 1)
    w = filter_entries(df, start=start, end=as_of)
    return {
        "window": f"Last {days} days",
        "entries": len(w),
        "entries_per_week": round(len(w) / days * 7, 1),
        "avg_severity": round(w["severity"].mean(), 1) if len(w) else None,
        "max_severity": int(w["severity"].max()) if len(w) else None,
        "most_common": w["symptom"].mode().iat[0] if len(w) else None,
    }


# ---------- SR-05: logging consistency ----------

# Percent of days between the first and last entry that have an entry.
def logging_consistency(df):
    """Percent of calendar days between first and last entry that have an entry."""
    if df.empty:
        return 0.0, 0, 0
    span = (df["date"].max() - df["date"].min()).days + 1
    logged = df["date"].dt.normalize().nunique()
    return round(100 * logged / span, 1), logged, span


# ---------- SR-04: simple day grouping ----------

# Groups each day into a type (mild, moderate, flare-up) using simple rules.
def classify_days(df):
    """
        Group each day by its worst severity and that day's sleep/stress (rule-based, not ML).
    """
    if df.empty:
        return pd.DataFrame()
    day = df.groupby(df["date"].dt.normalize()).agg(
        max_severity=("severity", "max"),
        sleep_hours=("sleep_hours", "mean"),
        stress_level=("stress_level", "mean"),
        symptoms=("symptom", lambda s: ", ".join(sorted(set(s)))),
    )

    # Picks the day type for one day.
    def label(r):
        if r.max_severity >= 7:
            if pd.notna(r.stress_level) and r.stress_level >= 7:
                return "High-stress flare-up"
            if pd.notna(r.sleep_hours) and r.sleep_hours < 6:
                return "Low-sleep flare-up"
            return "Flare-up (other)"
        if r.max_severity >= 4:
            return "Moderate day"
        return "Mild day"

    day["day_type"] = day.apply(label, axis=1)
    return day


# ---------- helpers for the summary (FR-11) ----------

# Compares the first half of the period with the second half.
def trend_direction(df):
    """Compare average severity in the first vs second half of the period."""
    if len(df) < 4:
        return "not enough data to judge a trend"
    mid = df["date"].min() + (df["date"].max() - df["date"].min()) / 2
    first = df[df["date"] <= mid]["severity"].mean()
    second = df[df["date"] > mid]["severity"].mean()
    if pd.isna(first) or pd.isna(second):
        return "not enough data to judge a trend"
    diff = second - first
    if abs(diff) < 0.5:
        return f"roughly stable (avg {first:.1f} -> {second:.1f})"
    word = "increasing" if diff > 0 else "decreasing"
    return f"{word} (avg {first:.1f} in first half -> {second:.1f} in second half)"


# Finds the week with the highest average severity.
def worst_week(df):
    """The week with the highest average severity (needs >= 2 entries)."""
    w = weekly_series(df)
    w = w[w["entries"] >= 2]
    if w.empty:
        return None
    start = w["avg_severity"].idxmax()
    return start, start + pd.Timedelta(days=6), w.at[start, "avg_severity"], int(w.at[start, "entries"])


# =====================================================================
# --- helpers for the dashboard ---
# =====================================================================

# Worst severity for each calendar day (used by the calendar chart).
def daily_max_severity(df):
    """One value per calendar day: the worst severity logged that day (NaN = nothing logged)."""
    if df.empty:
        return pd.Series(dtype=float)
    daily = df.groupby(df["date"].dt.normalize())["severity"].max()
    full_range = pd.date_range(daily.index.min(), daily.index.max(), freq="D")
    return daily.reindex(full_range)


# Average severity per week for each symptom (weekly lines).
def weekly_severity_by_symptom(df):
    """Rows = week start, columns = symptom, values = average severity that week."""
    if df.empty:
        return pd.DataFrame()
    return (df.set_index("date").groupby("symptom")["severity"]
              .resample("W-MON", label="left", closed="left").mean()
              .unstack(level=0))


SLEEP_BINS = ([0, 6, 8, 24.1], ["Under 6 h", "6-8 h", "Over 8 h"])
STRESS_BINS = ([0, 3.5, 6.5, 10.1], ["Low (1-3)", "Medium (4-6)", "High (7-10)"])


# Average severity per group, such as short, medium and long sleep.
def severity_by_bucket(df, column, bins):
    """Average severity per group, e.g. sleep 'Under 6 h' vs '6-8 h' vs 'Over 8 h'."""
    edges, labels = bins
    vals = df[[column, "severity"]].dropna()
    if vals.empty:
        return pd.DataFrame(columns=["avg_severity", "entries"])
    groups = pd.cut(vals[column], bins=edges, labels=labels, right=False)
    out = vals.groupby(groups, observed=False)["severity"].agg(["mean", "count"])
    out.columns = ["avg_severity", "entries"]
    out["avg_severity"] = out["avg_severity"].round(1)
    return out


# Last 7 days compared with the 7 days before (dashboard cards).
def week_vs_previous(df, as_of):
    """Last 7 days vs the 7 days before that, for the summary cards."""
    as_of = pd.Timestamp(as_of)
    this = filter_entries(df, start=as_of - pd.Timedelta(days=6), end=as_of)
    prev = filter_entries(df, start=as_of - pd.Timedelta(days=13), end=as_of - pd.Timedelta(days=7))

    # Counts, average severity and severe episodes for one week.
    def stats(w):
        return {"episodes": len(w),
                "avg_severity": round(w["severity"].mean(), 1) if len(w) else None,
                "severe": int((w["severity"] >= 8).sum())}
    return stats(this), stats(prev)


# Writes the plain-English findings shown at the top of the dashboard.
def highlights(df):
    """3-5 plain-English sentences for the top of the dashboard."""
    if df.empty:
        return []
    out = []
    freq = frequency_table(df)
    top = freq.index[0]
    out.append(f"**{top}** is your most frequently logged symptom ({int(freq.iloc[0]['entries'])} times).")

    trend = trend_direction(df[df["symptom"] == top])
    if trend.startswith("increasing"):
        out.append(f"Your {top.lower()} has been **getting worse** over this period.")
    elif trend.startswith("decreasing"):
        out.append(f"Your {top.lower()} has been **getting better** over this period.")
    elif trend.startswith("roughly"):
        out.append(f"Your {top.lower()} severity has been **fairly steady**.")

    sleep = severity_by_bucket(df, "sleep_hours", SLEEP_BINS)
    if len(sleep) and sleep["entries"].min() >= 3:  # need a few entries in every group
        low, high = sleep.iloc[0]["avg_severity"], sleep.iloc[-1]["avg_severity"]
        if low - high >= 1:
            out.append(f"Symptoms were **more severe after short sleep** (avg {low} after under 6 h vs {high} after over 8 h).")

    stress = severity_by_bucket(df, "stress_level", STRESS_BINS)
    if len(stress) and stress["entries"].min() >= 3:
        lo, hi = stress.iloc[0]["avg_severity"], stress.iloc[-1]["avg_severity"]
        if hi - lo >= 1:
            out.append(f"Symptoms were **more severe on high-stress days** (avg {hi} vs {lo} on low-stress days).")

    trig = trigger_table(df)
    if not trig.empty:
        overall = df["severity"].mean()
        worst = trig[trig["entries"] >= 3].sort_values("avg_severity_with", ascending=False)
        if len(worst) and worst.iloc[0]["avg_severity_with"] - overall >= 0.5:
            t = worst.iloc[0]
            out.append(f"Entries tagged **{t['trigger']}** averaged {t['avg_severity_with']} severity, "
                       f"above your overall {overall:.1f}.")
    return out
