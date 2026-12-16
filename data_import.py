"""
data_import.py - Reading a CSV symptom dataset and checking it.

Requirements covered:
  FR-05  import a symptom timeline dataset in CSV format
  FR-06  validate imported data and report problems

Real-world CSVs never use our exact column names ("Intensity" instead of
"severity", etc.), so the import works in three steps:
  1. guess_mapping()  - suggest which CSV column feeds which internal field
  2. apply_mapping()  - rename/select columns into our internal schema
  3. validate()       - split rows into good rows and a list of problems
"""

import pandas as pd

# Header keywords used to guess which CSV column is which
FIELD_ALIASES = {
    "date": ["date", "day", "timestamp", "datetime", "logged"],
    "symptom": ["symptom", "type", "condition", "complaint", "name"],
    "severity": ["severity", "intensity", "pain", "level", "score", "rating"],
    "duration_hours": ["duration", "hours", "length"],
    "notes": ["note", "comment", "description", "remarks"],
    "sleep_hours": ["sleep"],
    "stress_level": ["stress"],
    "triggers": ["trigger", "tag", "cause"],
}
REQUIRED = ["date", "symptom", "severity"]
OPTIONAL = [f for f in FIELD_ALIASES if f not in REQUIRED]


# Guesses which CSV column matches each app field, using header keywords.
def guess_mapping(csv_columns):
    """Return {internal_field: csv_column or None} using simple word matching."""
    mapping, used = {}, set()
    for field, aliases in FIELD_ALIASES.items():
        mapping[field] = None
        for col in csv_columns:
            if col in used:
                continue
            if any(alias in col.lower() for alias in aliases):
                mapping[field] = col
                used.add(col)
                break
    return mapping


# Renames the CSV columns to the app's field names.
def apply_mapping(raw_df, mapping):
    """Build a DataFrame with our internal column names from the raw CSV."""
    out = pd.DataFrame(index=raw_df.index)
    for field, csv_col in mapping.items():
        out[field] = raw_df[csv_col] if csv_col else None
    return out


# Checks every row; returns the clean rows and a list of problems.
def validate(df):
    """
    Check each row. Returns (clean_df, problems) where problems is a list of
    dicts like {"row": 7, "field": "severity", "problem": "..."}.
    Row numbers match what you'd see in Excel (header = row 1).
    Rows with problems in REQUIRED fields are dropped; bad OPTIONAL values
    are just blanked out (the row is still useful).
    """
    df = df.copy()
    problems = []
    keep = pd.Series(True, index=df.index)

    # Records one problem (row number, field, message).
    def report(idx, field, msg):
        problems.append({"row": int(idx) + 2, "field": field, "problem": msg})

    # --- date: must exist and be a real date
    parsed = pd.to_datetime(df["date"], errors="coerce", format="mixed")
    for idx in df.index[df["date"].isna() | (df["date"].astype(str).str.strip() == "")]:
        report(idx, "date", "missing date")
        keep[idx] = False
    for idx in df.index[parsed.isna() & df["date"].notna() & (df["date"].astype(str).str.strip() != "")]:
        report(idx, "date", f"not a valid date: '{df.at[idx, 'date']}'")
        keep[idx] = False
    df["date"] = parsed.dt.strftime("%Y-%m-%d")

    # --- symptom: must be non-empty text
    sym = df["symptom"].astype("string").str.strip()
    for idx in df.index[sym.isna() | (sym == "")]:
        report(idx, "symptom", "missing symptom name")
        keep[idx] = False
    df["symptom"] = sym.str.title()

    # --- severity: must be a whole number 1..10
    sev = pd.to_numeric(df["severity"], errors="coerce")
    for idx in df.index[df["severity"].isna()]:
        report(idx, "severity", "missing severity")
        keep[idx] = False
    for idx in df.index[df["severity"].notna() & (sev.isna() | (sev < 1) | (sev > 10))]:
        report(idx, "severity", f"severity must be 1-10, got '{df.at[idx, 'severity']}'")
        keep[idx] = False
    df["severity"] = sev.round()

    # --- optional numeric fields: blank out impossible values, keep the row
    ranges = {"duration_hours": (0, 72), "sleep_hours": (0, 24), "stress_level": (1, 10)}
    for field, (lo, hi) in ranges.items():
        vals = pd.to_numeric(df[field], errors="coerce")
        bad = df[field].notna() & (vals.isna() | (vals < lo) | (vals > hi))
        for idx in df.index[bad & keep]:
            report(idx, field, f"value '{df.at[idx, field]}' outside {lo}-{hi}; left blank")
        vals[bad] = None
        df[field] = vals

    clean = df[keep].copy()
    clean["severity"] = clean["severity"].astype(int)
    clean["source"] = "import"
    clean["context_synthetic"] = 0
    return clean, problems


# True if every row already has both sleep and stress values.
def has_context(df):
    """True only if every row already has both sleep and stress values."""
    return df["sleep_hours"].notna().all() and df["stress_level"].notna().all()
