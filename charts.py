"""
charts.py - Every chart in the app, built with Plotly.

Plotly charts are interactive: hover to see exact values, drag to zoom,
double-click to reset. Each function takes data from analysis.py and returns
a figure. app.py displays it with st.plotly_chart(fig).
"""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

TEAL = "#0F766E"
PALETTE = ["#0F766E", "#F97316", "#6366F1", "#E11D48", "#0EA5E9", "#84CC16", "#A855F7"]
SEVERITY_SCALE = [[0, "#FEF2F2"], [0.3, "#FCA5A5"], [0.6, "#EF4444"], [1, "#7F1D1D"]]


# Applies the shared look (background, fonts, grid) to every chart.
def _style(fig, height=320):
    """Shared look: white card background, light grid, clean font."""
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=30, b=10),
        paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Inter, -apple-system, Segoe UI, sans-serif", size=12, color="#334155"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None),
        hoverlabel=dict(bgcolor="white", font_size=12),
    )
    fig.update_xaxes(showgrid=False, linecolor="#E2E8F0")
    fig.update_yaxes(gridcolor="#F1F5F9", zeroline=False)
    return fig


# Calendar heatmap: one square per day, colored by worst severity.
def calendar(daily):
    """FR-08: one square per day, colored by that day's worst severity."""
    first_monday = daily.index[0] - pd.Timedelta(days=daily.index[0].weekday())
    n_weeks = (daily.index[-1] - first_monday).days // 7 + 1
    z = np.full((7, n_weeks), np.nan)
    hover = np.full((7, n_weeks), "", dtype=object)
    for day, sev in daily.items():
        w = (day - first_monday).days // 7
        z[day.weekday(), w] = sev
        hover[day.weekday(), w] = f"{day:%a %b %d, %Y}<br>" + (
            f"Worst severity: {int(sev)}/10" if sev == sev else "Nothing logged")
    week_starts = [first_monday + pd.Timedelta(weeks=w) for w in range(n_weeks)]
    fig = go.Figure(go.Heatmap(
        z=z, x=[d.strftime("%b %d") for d in week_starts],
        y=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        text=hover, hoverinfo="text", colorscale=SEVERITY_SCALE, zmin=0, zmax=10,
        xgap=3, ygap=3, colorbar=dict(title="Severity", thickness=12, len=0.9),
    ))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(tickangle=0, nticks=8)
    _style(fig, height=260)
    fig.update_layout(plot_bgcolor="#F1F5F9")   # grey gaps = days with nothing logged
    return fig


# Line chart of average severity per week, one line per symptom.
def weekly_lines(weekly):
    """FR-08: average severity per week, one line per symptom."""
    long = weekly.reset_index().melt(id_vars=weekly.index.name or "index",
                                     var_name="Symptom", value_name="Average severity")
    long = long.rename(columns={weekly.index.name or "index": "Week"}).dropna()
    fig = px.line(long, x="Week", y="Average severity", color="Symptom", markers=True,
                  color_discrete_sequence=PALETTE)
    fig.update_traces(line=dict(width=2.5), marker=dict(size=7))
    fig.update_yaxes(range=[0, 10.5])
    return _style(fig)


# Bar chart of average severity by sleep or stress group.
def bucket_bars(groups, title, color):
    """FR-10: average severity per sleep/stress group."""
    g = groups.reset_index()
    g.columns = ["Group", "Average severity", "Entries"]
    fig = px.bar(g, x="Group", y="Average severity", text="Average severity",
                 hover_data={"Entries": True}, color_discrete_sequence=[color])
    fig.update_traces(texttemplate="%{text}", textposition="outside", width=0.55)
    fig.update_yaxes(range=[0, 10.5])
    fig.update_layout(title=dict(text=title, font=dict(size=14)))
    fig.update_xaxes(title=None)
    return _style(fig, height=300)


# Bar chart of average severity per trigger tag.
def trigger_bars(trig, overall):
    """SR-01: average severity per trigger tag, against the overall average."""
    t = trig.sort_values("avg_severity_with")
    fig = px.bar(t, x="avg_severity_with", y="trigger", orientation="h",
                 text="avg_severity_with", hover_data={"entries": True},
                 labels={"avg_severity_with": "Average severity", "trigger": ""},
                 color="avg_severity_with", color_continuous_scale=["#99F6E4", "#0F766E"])
    fig.update_traces(textposition="outside")
    fig.add_vline(x=overall, line_dash="dash", line_color="#64748B",
                  annotation_text=f"Your average {overall:.1f}", annotation_position="top")
    fig.update_xaxes(range=[0, 10.5])
    fig.update_layout(coloraxis_showscale=False)
    return _style(fig, height=60 + 42 * len(t))


DAY_COLORS = {"Mild day": "#86EFAC", "Moderate day": "#FCD34D", "Flare-up (other)": "#FB923C",
              "Low-sleep flare-up": "#EF4444", "High-stress flare-up": "#991B1B"}


# Bar chart of how many days fell into each day type.
def day_type_bars(counts):
    """SR-04: how many days fell into each type."""
    c = counts.reset_index()
    c.columns = ["Day type", "Days"]
    fig = px.bar(c, x="Days", y="Day type", orientation="h", text="Days",
                 color="Day type", color_discrete_map=DAY_COLORS)
    fig.update_traces(textposition="outside")
    fig.update_layout(showlegend=False)
    fig.update_yaxes(title=None)
    return _style(fig, height=280)


# Heatmap of the correlation matrix.
def correlation_heatmap(corr):
    """FR-10 (advanced): Pearson correlation matrix."""
    fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r",
                    zmin=-1, zmax=1, aspect="auto")
    return _style(fig, height=340)


# Bar chart of how many entries had each severity.
def severity_histogram(dist):
    """FR-09: number of entries at each severity level."""
    d = dist.reset_index()
    d.columns = ["Severity", "Entries"]
    fig = px.bar(d, x="Severity", y="Entries", color_discrete_sequence=[TEAL])
    fig.update_xaxes(dtick=1)
    return _style(fig, height=260)


# Donut chart of each symptom's share of entries.
def symptom_donut(freq):
    """Home page: share of entries per symptom."""
    f = freq.reset_index()
    fig = px.pie(f, names="symptom", values="entries", hole=0.6,
                 color_discrete_sequence=PALETTE)
    fig.update_traces(textinfo="percent+label", textposition="outside")
    fig.update_layout(showlegend=False)
    return _style(fig, height=300)
