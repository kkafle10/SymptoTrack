"""
app.py - Streamlit interface for SymptoTrack.
Run with: streamlit run app.py

Pages:
  Home            overview
  Log Symptom     FR-01, FR-02, FR-03, SR-01
  Manage Entries  FR-04
  Import Data     FR-05, FR-06, FR-07
  Dashboard       FR-08, FR-09, FR-10, SR-01, SR-02, SR-04, SR-05
  Summary         FR-11, FR-12, SR-03
The disclaimer appears on every page (FR-13).
"""

from datetime import date

import pandas as pd
import streamlit as st

import analysis
import charts
import data_import
import database
import styles
import summary
import synthetic

st.set_page_config(page_title="SymptoTrack", page_icon="🩺", layout="wide")
styles.apply()

COMMON_SYMPTOMS = ["Migraine", "Tension Headache", "Headache", "Fatigue", "Nausea",
                   "Dizziness", "Lower Back Pain", "Back Pain", "Joint Pain",
                   "Muscle Soreness", "Heartburn", "Stomach Ache", "Anxiety",
                   "Insomnia", "Brain Fog", "Sore Throat", "Cough", "Shortness of Breath",
                   "Chest Tightness", "Bloating"]
COMMON_TRIGGERS = ["caffeine", "alcohol", "screen time", "poor sleep",
                   "skipped meal", "travel", "exercise", "weather", "stress"]


# Message shown when there are no entries yet.
def empty_state():
    st.info("No entries yet. Log a symptom or import a CSV to get started.", icon="📭")


# The form used for both adding and editing an entry; returns the values when saved.
def entry_form(defaults, key):
    """
    The form used for both creating and editing.
    Returns the entered values as a dict when submitted, otherwise None.
    """
    with st.form(key, clear_on_submit=(key == "new"), border=True):
        st.markdown("##### Symptom")
        c1, c2, c3 = st.columns(3)
        entry_date = c1.date_input("Date *", value=defaults.get("date", date.today()),
                                   max_value=date.today())
        options = sorted(set(COMMON_SYMPTOMS + [defaults.get("symptom", "Migraine")])) + ["Other..."]
        choice = c2.selectbox("Symptom *", options,
                              index=options.index(defaults.get("symptom", "Migraine")))
        other = c2.text_input("If Other, type the symptom name", placeholder="e.g. Sore throat")
        severity = c3.slider("Severity *", 1, 10, int(defaults.get("severity", 5)),
                             help="1 = barely noticeable, 10 = worst imaginable")

        st.markdown("##### Details (optional)")
        c4, c5 = st.columns([1, 2])
        has_dur = defaults.get("duration_hours") is not None
        duration = c4.number_input("Duration (hours)", 0.0, 72.0, step=0.5,
                                   value=float(defaults["duration_hours"]) if has_dur else None)
        notes = c5.text_area("Notes", value=defaults.get("notes") or "", height=68,
                             placeholder="What were you doing? What helped?")

        st.markdown("##### Context (optional)")
        c6, c7, c8 = st.columns([1, 1, 2])
        has_sleep = defaults.get("sleep_hours") is not None
        sleep = c6.number_input("Sleep last night (h)", 0.0, 24.0, step=0.5,
                                value=float(defaults["sleep_hours"]) if has_sleep else None)
        has_stress = defaults.get("stress_level") is not None
        stress = c7.number_input("Stress level (1-10)", 1, 10, step=1,
                                 value=int(defaults["stress_level"]) if has_stress else None)
        current_tags = [t.strip() for t in (defaults.get("triggers") or "").split(",") if t.strip()]
        tags = c8.multiselect("Possible triggers", sorted(set(COMMON_TRIGGERS + current_tags)),
                              default=current_tags)

        submitted = st.form_submit_button("Save entry", type="primary", use_container_width=False)

    if not submitted:
        return None
    symptom = other.strip().title() if choice == "Other..." else choice
    if not symptom:  # validation: a name is required
        st.error("Please type a symptom name when choosing 'Other...'.")
        return None
    return {
        "date": entry_date.isoformat(),
        "symptom": symptom,
        "severity": int(severity),
        "duration_hours": duration,
        "notes": notes.strip() or None,
        "sleep_hours": sleep,
        "stress_level": stress,
        "triggers": ", ".join(tags) or None,
    }


# Prepares the entries table for display (friendly column names, newest first).
def pretty_entries(df):
    """Entries table with friendly column names for display."""
    out = df.sort_values(["date", "id"], ascending=False).copy()
    out["date"] = out["date"].dt.date
    out["context_synthetic"] = out["context_synthetic"].map({1: "Simulated", 0: ""}).fillna("")
    return out.rename(columns={
        "id": "#", "date": "Date", "symptom": "Symptom", "severity": "Severity",
        "duration_hours": "Duration (h)", "notes": "Notes", "sleep_hours": "Sleep (h)",
        "stress_level": "Stress", "triggers": "Triggers", "source": "Source",
        "context_synthetic": "Context"})


SEVERITY_COL = st.column_config.ProgressColumn("Severity", min_value=0, max_value=10, format="%d")


# ---- pages ----

# Home page: summary cards, highlights, symptom mix and getting started.
def page_home():
    styles.page_header("SymptoTrack",
                       "Turn everyday symptom notes into clear patterns and a summary "
                       "you can bring to your doctor.", tag="Symptom Insights & Health Summaries")
    df = database.get_all_entries()

    if df.empty:
        empty_state()
    else:
        pct, logged, span = analysis.logging_consistency(df)
        m = st.columns(4)
        m[0].metric("Total entries", len(df))
        m[1].metric("Symptoms tracked", df["symptom"].nunique())
        m[2].metric("Average severity", f"{df['severity'].mean():.1f} / 10")
        m[3].metric("Days logged", f"{pct}%", help=f"{logged} of {span} days")

        c1, c2 = st.columns([3, 2], gap="large")
        with c1:
            styles.section("What stands out")
            with st.container(border=True):
                for s in analysis.highlights(df):
                    st.markdown("- " + s)
        with c2:
            styles.section("Symptom mix")
            st.plotly_chart(charts.symptom_donut(analysis.frequency_table(df)),
                            config={"displayModeBar": False})

    styles.section("What you can do")
    cols = st.columns(4)
    features = [
        ("📝", "Log symptoms", "Record date, severity, duration, notes, sleep, stress and triggers."),
        ("📥", "Import history", "Upload a CSV diary. Problems are checked and reported row by row."),
        ("📊", "See patterns", "Calendar, trends, and how sleep, stress and triggers relate to severity."),
        ("📄", "Share a summary", "A one-page, doctor-ready summary to copy, or download as text or PDF."),
    ]
    for col, (icon, title, text) in zip(cols, features):
        with col:
            styles.feature_card(icon, title, text)

    styles.section("Getting started")
    styles.step(1, "<b>Add data</b>: use <i>Log Symptom</i> for a single entry or <i>Import Data</i> for a CSV.")
    styles.step(2, "<b>Explore</b>: open the <i>Dashboard</i> and filter by symptom or date range.")
    styles.step(3, "<b>Share</b>: create your <i>Summary</i> before an appointment and download it.")


# Log Symptom page: add a new entry and show the most recent ones.
def page_log():
    styles.page_header("Log a symptom", "Fields marked * are required. Everything else is optional "
                       "but makes the patterns more useful.")
    values = entry_form({}, key="new")
    if values:
        values["source"] = "manual"
        new_id = database.add_entry(values)
        st.success(f"Saved entry #{new_id}: {values['symptom']} ({values['severity']}/10) on {values['date']}.",
                   icon="✅")

    df = database.get_all_entries()
    if not df.empty:
        styles.section("Recent entries")
        st.dataframe(pretty_entries(df).head(5), hide_index=True, width="stretch",
                     column_config={"Severity": SEVERITY_COL})


# Manage Entries page: view all entries, edit one, or delete one.
def page_manage():
    styles.page_header("Manage entries", "Review everything you've logged, fix mistakes, or remove entries.")
    df = database.get_all_entries()
    if df.empty:
        empty_state()
        return

    st.dataframe(pretty_entries(df), hide_index=True, width="stretch", height=300,
                 column_config={"Severity": SEVERITY_COL})

    labels = {int(r.id): f"#{r.id} · {r.date:%b %d, %Y} · {r.symptom} ({r.severity}/10)"
              for r in df.sort_values(["date", "id"], ascending=False).itertuples()}
    styles.section("Edit or delete", None)
    entry_id = st.selectbox("Choose an entry", list(labels), format_func=labels.get)
    row = df[df["id"] == entry_id].iloc[0]
    defaults = {k: (None if pd.isna(v) else v) for k, v in row.to_dict().items()}
    defaults["date"] = row["date"].date()

    tab_edit, tab_delete = st.tabs(["✏️ Edit", "🗑️ Delete"])
    with tab_edit:
        values = entry_form(defaults, key=f"edit_{entry_id}")
        if values:
            # If the user edits sleep/stress by hand, it is no longer synthetic.
            if values["sleep_hours"] != defaults["sleep_hours"] or values["stress_level"] != defaults["stress_level"]:
                values["context_synthetic"] = 0
            database.update_entry(entry_id, values)
            st.toast(f"Entry #{entry_id} updated", icon="✅")
            st.rerun()
    with tab_delete:
        st.warning(f"This permanently removes **{labels[entry_id]}**.")
        if st.button("Delete this entry", type="primary"):
            database.delete_entry(entry_id)
            st.toast(f"Entry #{entry_id} deleted", icon="🗑️")
            st.rerun()
            st.divider()
        if st.checkbox("Delete ALL entries instead", key="confirm_all"):
            if st.button("Delete all entries"):
                database.clear_all()
                st.toast("All entries deleted", icon="🗑️")
                st.rerun()


# Import Data page: upload a CSV, match columns, validate, add context, save.
def page_import():
    styles.page_header("Import a dataset", "Upload a CSV symptom diary. SymptoTrack matches the columns, "
                       "checks every row, and fills missing context if you want.")
    file = st.file_uploader("CSV file (needs at least a date, a symptom and a severity column)", type="csv")
    if not file:
        st.caption("Try the files in the project's `sample_data` folder.")
        return

    try:
        raw = pd.read_csv(file, dtype=str, keep_default_na=False, na_values=[""])
    except Exception as e:  # unreadable file
        st.error(f"Could not read that file as CSV: {e}")
        return

    with st.expander(f"Preview: {len(raw)} rows, {len(raw.columns)} columns", expanded=False):
        st.dataframe(raw.head(10), hide_index=True, width="stretch")

    # Step 1: column mapping (auto-guessed, user can change)
    styles.section("1 · Match columns", None, "We guessed which column is which. Change anything that's wrong.")
    guess = data_import.guess_mapping(list(raw.columns))
    choices = ["(none)"] + list(raw.columns)
    mapping = {}
    with st.container(border=True):
        cols = st.columns(4)
        for i, field in enumerate(data_import.FIELD_ALIASES):
            label = field.replace("_", " ").capitalize() + (" *" if field in data_import.REQUIRED else "")
            picked = cols[i % 4].selectbox(label, choices,
                                           index=choices.index(guess[field]) if guess[field] else 0,
                                           key=f"map_{field}")
            mapping[field] = None if picked == "(none)" else picked
    missing = [f for f in data_import.REQUIRED if not mapping[f]]
    if missing:
        st.error(f"Please choose a column for: {', '.join(missing)}")
        return

    # Step 2: validation 
    styles.section("2 · Check the data", None)
    clean, problems = data_import.validate(data_import.apply_mapping(raw, mapping))
    m1, m2, m3 = st.columns(3)
    m1.metric("Rows in file", len(raw))
    m2.metric("Valid rows", len(clean))
    m3.metric("Issues found", len(problems))
    if problems:
        st.warning("Rows with a bad date, symptom or severity are skipped. Bad optional values are left blank.")
        st.dataframe(pd.DataFrame(problems).rename(columns=str.capitalize), hide_index=True, width="stretch")
    else:
        st.success("No problems found.", icon="✅")

    # Step 3: synthetic context 
    styles.section("3 · Context data", None)
    link, use_synth = 0.0, False
    with st.container(border=True):
        if data_import.has_context(clean):
            st.write("This dataset already has sleep and stress values for every row.")
        else:
            st.write("Some or all rows have **no sleep/stress values**. SymptoTrack can fill them with "
                     "simulated values so the analysis can run. Simulated rows are flagged, and the "
                     "summary says so.")
            use_synth = st.toggle("Generate synthetic sleep & stress for missing values", value=True)
            link = st.slider("Simulated link to severity", 0.0, 1.0, 0.6, 0.1, disabled=not use_synth,
                             help="0 = pure random noise. 1 = worse days get less sleep and more stress.")
    if use_synth:
        clean = synthetic.add_synthetic_context(clean, link_strength=link)

    # Step 4: save
    styles.section("4 · Import")
    c1, c2 = st.columns([1, 3])
    replace = c2.checkbox("Replace existing entries (start fresh)", value=False)
    if c1.button(f"Import {len(clean)} rows", type="primary", disabled=clean.empty):
        if replace:
            database.clear_all()
        n = database.add_many(clean)
        st.success(f"Imported {n} rows. Open the Dashboard to see them.", icon="🎉")


# Dashboard page: filters, cards, highlights and the three chart tabs.
def page_dashboard():
    styles.page_header("Dashboard", "Your symptoms over time and what seems to go with the worse days. "
                       "Hover over any chart for details.")
    df = database.get_all_entries()
    if df.empty:
        empty_state()
        return

    # ---- Filters
    with st.container(border=True):
        c1, c2 = st.columns([2, 1])
        all_symptoms = sorted(df["symptom"].unique())
        chosen = c1.multiselect("Symptoms", all_symptoms, default=all_symptoms)
        rng = c2.date_input("Date range", value=(df["date"].min().date(), df["date"].max().date()))
    start, end = (rng if isinstance(rng, tuple) and len(rng) == 2 else (rng[0], rng[0]))
    data = analysis.filter_entries(df, chosen, start, end)
    if data.empty:
        st.warning("No entries match these filters.")
        return
    synth = int(data["context_synthetic"].fillna(0).sum())
    plot_cfg = {"displayModeBar": False}

    # ---- This week vs last week cards + logging consistency 
    as_of = data["date"].max()
    this_wk, prev_wk = analysis.week_vs_previous(data, as_of)
    pct, logged, span = analysis.logging_consistency(data)

    # Difference between this week and last week (None if either is missing).
    def delta(a, b):
        return None if a is None or b is None else round(a - b, 1)
    m = st.columns(4)
    # inverse: a rise is shown in red
    m[0].metric("Episodes this week", this_wk["episodes"],
                delta(this_wk["episodes"], prev_wk["episodes"]), delta_color="inverse",
                help=f"7 days ending {as_of:%b %d}, compared with the 7 days before")
    m[1].metric("Average severity", this_wk["avg_severity"] or "–",
                delta(this_wk["avg_severity"], prev_wk["avg_severity"]), delta_color="inverse")
    m[2].metric("Severe episodes (8+)", this_wk["severe"],
                delta(this_wk["severe"], prev_wk["severe"]), delta_color="inverse")
    m[3].metric("Days logged", f"{pct}%", help=f"{logged} of {span} days have an entry")

    # ---- Highlights
    with st.container(border=True):
        st.markdown("**💡 Highlights**")
        for sentence in analysis.highlights(data):
            st.markdown("- " + sentence)
        if synth:
            st.caption(f"Sleep/stress for {synth} of {len(data)} entries are simulated, "
                       "so sleep and stress highlights are illustrative only.")

    tab_time, tab_patterns, tab_adv = st.tabs(["📅 Over time", "🔍 Patterns", "🧪 Advanced statistics"])

    with tab_time:
        styles.section("Symptom calendar", None,
                       "Each square is a day. Darker red = worse day. Grey = nothing logged.")
        st.plotly_chart(charts.calendar(analysis.daily_max_severity(data)), config=plot_cfg)

        styles.section("How bad, week by week", None)
        st.plotly_chart(charts.weekly_lines(analysis.weekly_severity_by_symptom(data)), config=plot_cfg)

        styles.section("Your symptoms at a glance", None)
        freq = analysis.frequency_table(data).rename(columns={
            "entries": "Times logged", "avg_severity": "Average severity",
            "max_severity": "Worst severity", "avg_duration_h": "Typical length (h)",
            "first_seen": "First logged", "last_seen": "Last logged"})
        freq.index.name = "Symptom"
        st.dataframe(freq, width="stretch", column_config={
            "Average severity": st.column_config.ProgressColumn(min_value=0, max_value=10, format="%.1f")})

    with tab_patterns:
        styles.section("Do sleep and stress matter?", None,
                       "Average severity, grouped by sleep the night before and by stress that day.")
        c1, c2 = st.columns(2)
        for col, column, bins, title, color in [
                (c1, "sleep_hours", analysis.SLEEP_BINS, "Hours of sleep", "#0EA5E9"),
                (c2, "stress_level", analysis.STRESS_BINS, "Stress level", "#F97316")]:
            groups = analysis.severity_by_bucket(data, column, bins)
            if groups["entries"].sum() == 0:
                col.info(f"No {title.lower()} values recorded yet.")
            else:
                col.plotly_chart(charts.bucket_bars(groups, title, color), config=plot_cfg)
        if synth:
            st.warning(f"{synth} of {len(data)} entries use SIMULATED sleep/stress values.", icon="🧪")

        trig = analysis.trigger_table(data)
        if not trig.empty:
            styles.section("Possible triggers", None, "Average severity of entries with each tag.")
            st.plotly_chart(charts.trigger_bars(trig, data["severity"].mean()), config=plot_cfg)

        styles.section("What kind of days have you had?", None,
                       "Flare-up = worst severity 7+. Low-sleep = under 6 h. High-stress = stress 7+.")
        days = analysis.classify_days(data)
        order = ["Mild day", "Moderate day", "Flare-up (other)", "Low-sleep flare-up", "High-stress flare-up"]
        st.plotly_chart(charts.day_type_bars(days["day_type"].value_counts().reindex(order, fill_value=0)),
                        config=plot_cfg)
        with st.expander("Show day-by-day details"):
            st.dataframe(days.round(1).reset_index().rename(columns={"date": "day"})
                         .assign(day=lambda d: d["day"].dt.date),
                         hide_index=True, width="stretch")

    with tab_adv:
        styles.section("Correlation matrix", None,
                       "Pearson r: -1 = one rises as the other falls, +1 = they rise together, "
                       "0 = no linear relationship. Correlation is not causation.")
        corr = analysis.correlation_matrix(data)
        if corr.empty:
            st.info("Need at least 3 entries with sleep/stress values.")
        else:
            st.plotly_chart(charts.correlation_heatmap(corr), config=plot_cfg)
        styles.section("Severity distribution", None)
        st.plotly_chart(charts.severity_histogram(analysis.severity_distribution(data)), config=plot_cfg)
        styles.section("Time windows", None)
        st.dataframe(pd.DataFrame([analysis.window_stats(data, d, as_of) for d in (7, 30, 90)]),
                     hide_index=True, width="stretch")


# Summary page: builds the doctor summary and offers text and PDF downloads.
def page_summary():
    styles.page_header("Doctor summary", "A structured, one-page overview of your symptoms to bring "
                       "to an appointment.")
    df = database.get_all_entries()
    if df.empty:
        empty_state()
        return

    with st.container(border=True):
        c1, c2, c3 = st.columns([2, 2, 2])
        label = c1.text_input("Patient label (no real name needed)", "Patient")
        rng = c2.date_input("Period", value=(df["date"].min().date(), df["date"].max().date()))
        symptoms = c3.multiselect("Symptoms", sorted(df["symptom"].unique()),
                                  default=sorted(df["symptom"].unique()))
    start, end = (rng if isinstance(rng, tuple) and len(rng) == 2 else (rng[0], rng[0]))
    data = analysis.filter_entries(df, symptoms, start, end)
    text = summary.build_summary(data, label)

    c1, c2 = st.columns([3, 1], gap="large")
    with c1:
        styles.section("Summary", None, "Use the copy icon at the top-right of the box to copy it.")
        st.code(text, language=None, wrap_lines=True)  
    with c2:
        styles.section("Export", None)
        st.download_button("⬇️ Text file (.txt)", text, file_name="symptotrack_summary.txt",
                           mime="text/plain", width="stretch")
        st.download_button("⬇️ One-page PDF", summary.summary_to_pdf(text),
                           file_name="symptotrack_summary.pdf", mime="application/pdf",
                           type="primary", width="stretch")


# ---- layout ----

with st.sidebar:
    styles.sidebar_brand()
    PAGES = {
        "🏠 Home": page_home,
        "📝 Log Symptom": page_log,
        "🗂️ Manage Entries": page_manage,
        "📥 Import Data": page_import,
        "📊 Dashboard": page_dashboard,
        "📄 Summary": page_summary,
    }
    choice = st.radio("Navigate", list(PAGES), label_visibility="collapsed")
    _all = database.get_all_entries()
    styles.sidebar_stats(len(_all), _all["symptom"].nunique(),
                         _all["severity"].mean() if len(_all) else float("nan"))
    st.divider()
    with st.expander("⚙️ Demo tools"):
        if st.checkbox("I want to delete ALL entries"):
            if st.button("Reset data"):
                database.clear_all()
                st.rerun()

PAGES[choice]()
styles.disclaimer(summary.DISCLAIMER)   
