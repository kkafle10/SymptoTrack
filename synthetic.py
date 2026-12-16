"""
synthetic.py - Filling in missing sleep/stress context.

Requirement covered: FR-07 generate synthetic contextual variables when the
imported dataset has none.

Why: most public symptom datasets record the symptom but not the day's
sleep or stress, so there would be nothing to correlate against. We fill
the gaps with SIMULATED values, and every filled row is flagged
(context_synthetic = 1) so the summary can warn that any correlation
involving that context is simulated, not observed.

`link_strength` lets the demo show what an association would look like:
  0.0 -> sleep/stress are pure random noise (no relationship)
  1.0 -> worse symptom days tend to get less sleep / more stress
"""

import numpy as np
import pandas as pd


# Fills in missing sleep and stress with simulated values and flags those rows.
def add_synthetic_context(df, link_strength=0.0, seed=42):
    """Return a copy of df with missing sleep_hours / stress_level filled in."""
    rng = np.random.default_rng(seed)  # fixed seed = same numbers every run
    df = df.copy()
    n = len(df)

    # Severity rescaled to -1 .. +1 so it can nudge the random values.
    sev = pd.to_numeric(df["severity"], errors="coerce").fillna(5).to_numpy()
    sev_centered = (sev - 5.5) / 4.5

    # Sleep: centred on 7 hours, spread of ~1.2 h, clipped to 3-10 h.
    sleep = 7 + rng.normal(0, 1.2, n) - link_strength * 1.5 * sev_centered
    sleep = np.clip(np.round(sleep, 1), 3, 10)

    # Stress: centred on 5 (of 10), clipped to 1-10, whole numbers.
    stress = 5 + rng.normal(0, 1.8, n) + link_strength * 3 * sev_centered
    stress = np.clip(np.round(stress), 1, 10).astype(int)

    missing = df["sleep_hours"].isna() | df["stress_level"].isna()
    df.loc[df["sleep_hours"].isna(), "sleep_hours"] = sleep[df["sleep_hours"].isna().to_numpy()]
    df.loc[df["stress_level"].isna(), "stress_level"] = stress[df["stress_level"].isna().to_numpy()]
    df.loc[missing, "context_synthetic"] = 1
    return df
