"""
make_sample_data.py - Creates the demo CSV files in sample_data/.
  symptom_diary_sample.csv       50 valid rows, 12 symptoms, no sleep/stress columns
  symptom_diary_with_errors.csv  50 rows with 11 planted problems (FR-06)
The data is randomly generated and does not come from real people.
"""

import os

import numpy as np
import pandas as pd

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_data")
os.makedirs(OUT, exist_ok=True)

# symptom: (entries, typical severity, typical hours, notes, likely triggers)
PROFILE = {
    "Migraine": (10, 6.5, 4.0, ["Light sensitivity", "Had to lie down", "Took pain reliever",
                                "Woke up with it", "Aura before it started"],
                 ["screen time", "caffeine", "poor sleep", "skipped meal"]),
    "Fatigue": (8, 4.5, 6.0, ["Afternoon slump", "Hard to focus", "Long shift",
                              "Needed a nap"], ["poor sleep", "caffeine"]),
    "Tension Headache": (6, 4.0, 3.0, ["Tight neck and shoulders", "Dull band of pain",
                                       "Eased after a walk"], ["screen time", "stress"]),
    "Insomnia": (5, 5.0, 3.5, ["Could not fall asleep", "Woke at 3 am", "Mind racing"],
                 ["caffeine", "screen time", "alcohol"]),
    "Anxiety": (4, 5.5, 2.5, ["Racing thoughts", "Tight chest", "Before a deadline"], ["stress"]),
    "Lower Back Pain": (4, 5.0, 8.0, ["Worse after sitting", "Stiff in the morning",
                                      "Lifting at work"], ["exercise", "travel"]),
    "Nausea": (3, 3.5, 1.5, ["After lunch", "Mild, passed quickly"], ["skipped meal", "travel"]),
    "Heartburn": (3, 3.5, 2.0, ["After a spicy dinner", "Worse when lying down"],
                  ["alcohol", "caffeine"]),
    "Dizziness": (2, 4.0, 0.5, ["When standing up quickly", "Brief spinning"], ["skipped meal"]),
    "Joint Pain": (2, 4.5, 5.0, ["Knees after a run", "Wrists after typing"], ["exercise", "weather"]),
    "Brain Fog": (2, 4.0, 5.0, ["Hard to find words", "Slow thinking"], ["poor sleep"]),
    "Muscle Soreness": (1, 3.0, 24.0, ["After a new workout"], ["exercise"]),
}
START, END = pd.Timestamp("2026-10-05"), pd.Timestamp("2026-12-13")
COLS = ["Date", "Symptom Type", "Intensity", "Duration (hrs)", "Notes", "Tags"]


def make_rows(seed):
    rng = np.random.default_rng(seed)
    days = pd.date_range(START, END, freq="D")
    rows, used = [], set()
    for name, (n, sev_mean, hours, notes, tags) in PROFILE.items():
        picked = 0
        while picked < n:
            i = int(rng.integers(0, len(days)))
            if (name, i) in used:
                continue
            used.add((name, i))
            picked += 1
            drift = 0.8 * i / len(days)  # entries get slightly worse over the period
            sev = int(np.clip(round(rng.normal(sev_mean + drift, 1.3)), 1, 10))
            dur = round(max(0.5, rng.normal(hours, hours * 0.3)), 1)
            tag_list = [t for t in tags if rng.random() < 0.5]
            rows.append([days[i].date().isoformat(), name, sev, dur,
                         rng.choice(notes), ", ".join(tag_list)])
    rows.sort(key=lambda r: (r[0], r[1]))
    return rows


good = make_rows(seed=11)
pd.DataFrame(good, columns=COLS).to_csv(os.path.join(OUT, "symptom_diary_sample.csv"), index=False)

# Same kind of data, with problems planted at fixed positions (list index -> change).
bad = make_rows(seed=23)
PLANTED = {
    3: (0, "", "missing date"),
    7: (0, "2026-13-45", "impossible date"),
    11: (1, "", "missing symptom"),
    15: (2, "", "missing severity"),
    19: (2, 14, "severity out of range"),
    23: (0, "next Tuesday", "date is not a date"),
    28: (2, "bad", "severity not a number"),
    33: (2, 0, "severity below 1"),
    38: (3, -3, "negative duration (row kept, duration blanked)"),
    42: (0, "", "missing date"),
    46: (3, 99, "duration above 72 (row kept, duration blanked)"),
}
for idx, (col, value, label) in PLANTED.items():
    bad[idx][col] = value
    bad[idx][4] = label
# Two valid rows with a different date style, to show the importer is flexible.
bad[5][0] = pd.Timestamp(bad[5][0]).strftime("%b %d, %Y")
bad[5][4] = "unusual date style, still valid"
bad[30][0] = pd.Timestamp(bad[30][0]).strftime("%m/%d/%Y")
bad[30][4] = "unusual date style, still valid"
for r in bad:
    r[3] = f"{r[3]:g}"  # keep -3 and 99 looking like typed numbers
pd.DataFrame(bad, columns=COLS).to_csv(os.path.join(OUT, "symptom_diary_with_errors.csv"), index=False)

print(f"Wrote {len(good)} rows to sample_data/symptom_diary_sample.csv")
print(f"Wrote {len(bad)} rows to sample_data/symptom_diary_with_errors.csv")
