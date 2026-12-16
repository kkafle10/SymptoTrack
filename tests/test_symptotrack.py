"""
Unit tests for validation, import, analytics and summary. Run with: pytest
Each test uses a temporary database.
"""

import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import analysis
import data_import
import database
import summary
import synthetic


# Gives each test its own temporary database file.
@pytest.fixture
def db(tmp_path):
    return str(tmp_path / "test.db")


# Checks that an entry can be added, edited and deleted.
def test_create_edit_delete(db):  # FR-01..FR-04
    new_id = database.add_entry({"date": "2026-11-01", "symptom": "Migraine", "severity": 6,
                                 "duration_hours": 2.5, "notes": "test", "sleep_hours": 6.0,
                                 "stress_level": 7, "triggers": "caffeine"}, db)
    df = database.get_all_entries(db)
    assert len(df) == 1 and df.iloc[0]["severity"] == 6
    database.update_entry(new_id, {"severity": 8}, db)
    assert database.get_all_entries(db).iloc[0]["severity"] == 8
    database.delete_entry(new_id, db)
    assert database.get_all_entries(db).empty


# Checks that CSV headers are matched to the right fields.
def test_guess_mapping():  # FR-05
    m = data_import.guess_mapping(["Date", "Symptom Type", "Intensity", "Duration (hrs)", "Notes", "Tags"])
    assert m["date"] == "Date" and m["symptom"] == "Symptom Type"
    assert m["severity"] == "Intensity" and m["duration_hours"] == "Duration (hrs)"
    assert m["triggers"] == "Tags" and m["sleep_hours"] is None


# Checks that bad rows are rejected and reported.
def test_validation_reports_problems():  # FR-06
    raw = pd.DataFrame({
        "date": ["2026-11-01", None, "not a date", "2026-11-04", "2026-11-05"],
        "symptom": ["Migraine", "Migraine", "Fatigue", "", "Nausea"],
        "severity": ["5", "4", "3", "2", "15"],
    })
    for f in data_import.OPTIONAL:
        raw[f] = None
    clean, problems = data_import.validate(raw)
    assert len(clean) == 1
    fields = sorted(p["field"] for p in problems)
    assert fields == ["date", "date", "severity", "symptom"]


# Checks simulated values stay in range and are flagged.
def test_synthetic_context_in_range_and_flagged():  # FR-07
    df = pd.DataFrame({"severity": [1, 5, 10] * 10, "sleep_hours": None, "stress_level": None,
                       "context_synthetic": 0})
    out = synthetic.add_synthetic_context(df, link_strength=1.0)
    assert out["sleep_hours"].between(3, 10).all()
    assert out["stress_level"].between(1, 10).all()
    assert (out["context_synthetic"] == 1).all()
    # With a strong link, severity and stress should move together.
    assert out[["severity", "stress_level"]].astype(float).corr().iloc[0, 1] > 0.3


# Builds a small table of made-up entries used by several tests.
def sample_df():
    return pd.DataFrame({
        "id": range(6),
        "date": pd.to_datetime(["2026-11-01", "2026-11-02", "2026-11-02", "2026-11-05", "2026-11-08", "2026-11-09"]),
        "symptom": ["Migraine", "Migraine", "Fatigue", "Migraine", "Fatigue", "Migraine"],
        "severity": [3, 5, 4, 7, 2, 9],
        "duration_hours": [1, 2, 3, 4, None, 6],
        "notes": [None] * 6,
        "sleep_hours": [8, 7, 7, 5, 8, 4],
        "stress_level": [2, 4, 3, 7, 2, 9],
        "triggers": ["caffeine", "", None, "caffeine, travel", None, "travel"],
        "context_synthetic": [0] * 6,
    })


# Checks the symptom counts and severity distribution.
def test_frequency_and_distribution():  # FR-09
    df = sample_df()
    t = analysis.frequency_table(df)
    assert t.loc["Migraine", "entries"] == 4 and t.loc["Fatigue", "entries"] == 2
    assert analysis.severity_distribution(df).sum() == 6


# Checks severity rises with stress and falls with sleep.
def test_correlation_direction():  # FR-10
    corr = analysis.correlation_matrix(sample_df())
    assert corr.at["severity", "stress_level"] > 0.5
    assert corr.at["severity", "sleep_hours"] < -0.5


# Checks days-logged percent and trigger counts.
def test_consistency_and_triggers():  # SR-05, SR-01
    pct, logged, span = analysis.logging_consistency(sample_df())
    assert (logged, span) == (5, 9)
    trig = analysis.trigger_table(sample_df()).set_index("trigger")
    assert trig.at["caffeine", "entries"] == 2 and trig.at["travel", "entries"] == 2


# Checks the summary has every section, the disclaimer and a valid PDF.
def test_summary_has_sections_and_disclaimer():  # FR-11, FR-13, SR-03
    text = summary.build_summary(sample_df())
    for section in ["Reporting period", "1. OVERVIEW", "2. SYMPTOMS", "3. KEY TIME RANGES",
                    "4. POSSIBLE PATTERNS", "DISCLAIMER"]:
        assert section in text
    assert summary.summary_to_pdf(text)[:4] == b"%PDF"


# Checks the dashboard helper functions.
def test_plain_language_helpers():  # dashboard helpers
    df = sample_df()
    daily = analysis.daily_max_severity(df)
    assert len(daily) == 9 and daily.isna().sum() == 4   # 9 calendar days, 5 logged
    sleep = analysis.severity_by_bucket(df, "sleep_hours", analysis.SLEEP_BINS)
    assert sleep.loc["Under 6 h", "avg_severity"] == 8.0   # severities 7 and 9
    this_wk, prev_wk = analysis.week_vs_previous(df, "2026-11-09")
    assert this_wk["episodes"] == 3 and prev_wk["episodes"] == 3
    assert any("Migraine" in s for s in analysis.highlights(df))
