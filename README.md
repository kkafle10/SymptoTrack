# SymptoTrack - Symptom Insights and Health Summaries

A Streamlit app for logging symptoms, importing symptom datasets, spotting patterns, and producing a physician-oriented summary. **Not a diagnostic tool.**

## Features

- **Log symptoms** with date, symptom, severity (1-10), and optional duration, notes, sleep, stress and trigger tags
- **Edit and delete** entries, stored in a local SQLite database
- **Import CSV datasets** with automatic column matching and row-by-row validation reports
- **Simulated sleep and stress** for datasets that lack them; simulated rows are flagged everywhere they appear
- **Dashboard** with a symptom calendar, weekly trends, frequency table, sleep/stress/trigger patterns, day types and correlation analysis
- **Doctor summary** as plain text (copy or download) or a one-page PDF
- **Disclaimer** shown on every page and included in every summary

## Requirements coverage

| Page | Requirements |
|---|---|
| Log Symptom | FR-01, FR-02, FR-03, SR-01 |
| Manage Entries | FR-04 |
| Import Data | FR-05, FR-06, FR-07 |
| Dashboard | FR-08, FR-09, FR-10, SR-01, SR-02, SR-04, SR-05 |
| Summary | FR-11, FR-12, SR-03 |
| Every page | FR-13 |

## Setup

Requires Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

The app opens at http://localhost:8501. Stop it with Ctrl + C.

## Tests

```bash
pytest
```

The 9 unit tests cover entry storage, CSV column matching, validation, synthetic data, analytics and the summary.

## Sample data

`sample_data/` contains two demo files, 50 rows each:

- `symptom_diary_sample.csv`: valid entries across 12 symptoms, with no sleep or stress columns
- `symptom_diary_with_errors.csv`: the same kind of data with planted problems, to demonstrate validation

Both files are randomly generated and do not come from real people. `make_sample_data.py` recreates them.

Any CSV with a date, a symptom and a severity column (1-10) can be imported.

## Project structure

```
app.py               Streamlit pages and navigation
database.py          SQLite storage (add, read, update, delete)
data_import.py       CSV column mapping and validation
synthetic.py         Simulated sleep and stress values
analysis.py          Statistics used by the dashboard and summary
charts.py            Plotly charts
summary.py           Summary text and PDF export
styles.py            CSS theme and layout helpers
make_sample_data.py  Generates the demo CSV files
sample_data/         Demo CSV files
tests/               Unit tests
data/                SQLite database (created on first run, not committed)
```

## Notes

- Data is stored locally in `data/symptotrack.db`.
- Simulated sleep and stress values are flagged, and any patterns based on them are illustrative only.
- Day types (SR-04) are rule-based groupings, not machine learning.
- SymptoTrack is a tracking and communication aid. It does not diagnose, treat, or give medical advice.
