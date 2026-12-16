"""
summary.py - Builds the physician-oriented summary.

Requirements covered:
  FR-11  structured summary: time range, symptom trends, notable correlations
  FR-12  export / copy (plain text)
  FR-13  disclaimer is part of every summary
  SR-03  one-page PDF export
"""

from datetime import date

from fpdf import FPDF

import analysis

DISCLAIMER = (
    "SymptoTrack is a tracking and communication aid. It does not diagnose, "
    "treat, or give medical advice. Patterns shown are associations in "
    "self-reported data, not causes. Discuss all findings with a qualified "
    "healthcare provider."
)

NICE_NAMES = {"sleep_hours": "hours of sleep", "stress_level": "stress level",
              "duration_hours": "episode duration"}


# Builds the doctor summary as plain text, section by section.
def build_summary(df, patient_label="Patient"):
    """Return the summary as plain text (one string)."""
    if df.empty:
        return "No symptom entries in the selected range."

    start, end = df["date"].min().date(), df["date"].max().date()
    pct, logged, span = analysis.logging_consistency(df)
    freq = analysis.frequency_table(df)
    lines = []
    add = lines.append

    add("SYMPTOTRACK - SYMPTOM SUMMARY FOR CLINICAL VISIT")
    add(f"Prepared for: {patient_label}    Generated: {date.today():%b %d, %Y}")
    add(f"Reporting period: {start:%b %d, %Y} to {end:%b %d, %Y} ({span} days)")
    add("")

    add("1. OVERVIEW")
    add(f"- {len(df)} symptom entries across {logged} days ({pct}% of days in the period logged).")
    add(f"- Most frequent symptom: {freq.index[0]} ({int(freq.iloc[0]['entries'])} entries).")
    add(f"- Overall severity trend: {analysis.trend_direction(df)}.")
    add("")

    add("2. SYMPTOMS (severity on a 1-10 scale)")
    for name, r in freq.iterrows():
        dur = f", avg duration {r['avg_duration_h']} h" if r["avg_duration_h"] == r["avg_duration_h"] else ""
        trend = analysis.trend_direction(df[df["symptom"] == name])
        add(f"- {name}: {int(r['entries'])} entries, avg severity {r['avg_severity']}, "
            f"max {int(r['max_severity'])}{dur}. Trend: {trend}.")
    add("")

    add("3. KEY TIME RANGES")
    ww = analysis.worst_week(df)
    if ww:
        ws, we, avg, n = ww
        add(f"- Worst week: {ws:%b %d} - {we:%b %d, %Y} (avg severity {avg:.1f} over {n} entries).")
    recent = analysis.window_stats(df, 30, df["date"].max())
    add(f"- Last 30 days of the period: {recent['entries']} entries, "
        f"avg severity {recent['avg_severity']}, max {recent['max_severity']}.")
    severe = df[df["severity"] >= 8]
    add(f"- Severe episodes (severity 8+): {len(severe)}"
        + (f", most recent on {severe['date'].max():%b %d, %Y}." if len(severe) else "."))
    add("")

    add("4. POSSIBLE PATTERNS WITH CONTEXT")
    corr = analysis.correlation_matrix(df)
    if corr.empty:
        add("- Not enough context data recorded to look for patterns.")
    else:
        for col in [c for c in corr.columns if c != "severity"]:
            r = corr.at["severity", col]
            if r != r:  # NaN check
                continue
            direction = "higher" if r > 0 else "lower"
            if abs(r) < 0.1:
                add(f"- {NICE_NAMES[col].capitalize()}: no meaningful relationship with severity (r = {r:+.2f}).")
            else:
                add(f"- {NICE_NAMES[col].capitalize()}: {analysis.describe_strength(r)} association - "
                    f"more severe entries tended to come with {direction} {NICE_NAMES[col]} (r = {r:+.2f}).")
        synth = int(df["context_synthetic"].fillna(0).sum())
        if synth:
            add(f"  NOTE: sleep/stress for {synth} of {len(df)} entries were SIMULATED (synthetic) "
                f"because the source data did not include them. Treat those patterns as illustrative only.")
    trig = analysis.trigger_table(df)
    if not trig.empty:
        top = trig.head(3)
        parts = [f"{t.trigger} ({t.entries}x, avg severity {t.avg_severity_with})" for t in top.itertuples()]
        add(f"- Most-tagged possible triggers: {', '.join(parts)}.")
    add("")

    notes = df[df["notes"].fillna("").str.strip() != ""].sort_values("date").tail(3)
    if len(notes):
        add("5. RECENT PATIENT NOTES")
        for r in notes.itertuples():
            add(f"- {r.date:%b %d}: {r.symptom} ({r.severity}/10) - {r.notes}")
        add("")

    add("DISCLAIMER: " + DISCLAIMER)
    return "\n".join(lines)


# Turns the summary text into a one-page PDF.
def summary_to_pdf(text):
    """Return the summary as PDF bytes."""
    pdf = FPDF(format="Letter")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_margins(18, 15, 18)
    for i, line in enumerate(text.split("\n")):
        # Built-in PDF fonts only know Latin-1 characters.
        safe = line.encode("latin-1", "replace").decode("latin-1")
        if i == 0:
            pdf.set_font("Helvetica", "B", 14)
        elif safe[:2].strip(".").isdigit() or safe.startswith("DISCLAIMER"):
            pdf.set_font("Helvetica", "B", 11)
        else:
            pdf.set_font("Helvetica", "", 10)
        if safe.startswith("DISCLAIMER"):
            pdf.set_font("Helvetica", "I", 9)
        pdf.multi_cell(0, 5.5, safe or " ", new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
