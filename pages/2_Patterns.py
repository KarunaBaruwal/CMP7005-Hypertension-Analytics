"""Question-led charts for descriptive hypertension patterns in the local cohort."""

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from chart_theme import BLUE, INK, TEAL, show_chart
from population_filters import render_population_filters
from preprocessing import FACTOR_OPTIONS, load_data, prevalence_table
from ui import render_kpis, render_shell

st.set_page_config(page_title="Hypertension patterns | Charts", page_icon="🩺", layout="wide")
st.html(Path(__file__).resolve().parents[1] / "dashboard.css")

AGE_EDGES = [18, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 91]
AGE_LABELS = [f"{a}–{b - 1}" for a, b in zip(AGE_EDGES[:-1], AGE_EDGES[1:])]


@st.cache_data
def read_data():
    return load_data()[1]


def age_summary(data):
    """Use five-year age bands; withhold estimates for groups under 30."""
    labelled = data.assign(Age_band=pd.cut(
        data["Age"], bins=AGE_EDGES, labels=AGE_LABELS,
        right=False, include_lowest=True,
    ))
    summary = labelled.groupby("Age_band", observed=False).agg(
        Patients=("HTN_Flag", "size"), Cases=("HTN_Flag", "sum")
    ).reset_index()
    summary["Prevalence (%)"] = (100 * summary["Cases"] / summary["Patients"]).where(
        summary["Patients"] >= 30
    ).round(2)
    summary["Age midpoint"] = [
        (a + b - 1) / 2 for a, b in zip(AGE_EDGES[:-1], AGE_EDGES[1:])
    ]
    return summary


def section(number, question, description):
    section_labels = {
        "01": "BODY COMPOSITION", "02": "DAILY HABITS",
        "03": "AGE PROFILE", "04": "COMBINED SIGNALS",
    }
    st.html(
        f'<div class="pattern-section-heading"><span>{section_labels[number]}</span>'
        f'<h2>{question}</h2><p>{description}</p></div>'
    )


def finding(text, detail):
    st.markdown(f"**Finding.** {text}")
    st.caption(detail)


def table_alternative(title, frame):
    """Keep the chart's exact displayed values available without hover."""
    with st.expander(f"Data table · {title}"):
        readable = frame.rename(columns={column: column.replace("_", " ") for column in frame.columns})
        st.table(readable.reset_index(drop=True))


def draw_pie_chart(data, column, title):
    counts = (
        data[column]
        .astype("string")
        .fillna("Unknown")
        .value_counts()
        .rename_axis("Category")
        .reset_index(name="Patients")
    )

    counts["Percentage"] = (
        counts["Patients"] / counts["Patients"].sum() * 100
    )

    chart = alt.Chart(counts).mark_arc(
        innerRadius=55,
        outerRadius=100,
        stroke="white",
        strokeWidth=2,
    ).encode(
        theta=alt.Theta("Patients:Q"),
        color=alt.Color(
            "Category:N",
            scale=alt.Scale(
                range=[
                    "#08766b",
                    "#2563eb",
                    "#f59e0b",
                    "#8b5cf6",
                    "#94a3b8",
                ]
            ),
            legend=alt.Legend(
                title=None,
                orient="bottom",
            ),
        ),
        tooltip=[
            alt.Tooltip("Category:N"),
            alt.Tooltip("Patients:Q", format=",d"),
            alt.Tooltip("Percentage:Q", format=".1f"),
        ],
    )

    st.markdown(f"### {title}")

    show_chart(chart, 280)

    table_alternative(
        title,
        counts.round(2),
    )


data = read_data()
render_shell(
    active="Explore data",
    eyebrow="DATA PATTERNS",
    title="Explore the cohort",
    description="Four connected views of body composition, activity, age and combined stress patterns. All findings describe the selected records, not individual risk.",
)
filtered, _ = render_population_filters(data, key_prefix="patterns")
if filtered.empty:
    st.warning("No patients match these filters. Broaden one or more selections, or use Reset filters.")
    st.stop()

cases = int(filtered["HTN_Flag"].sum())
render_kpis([
    {"label": "Patients selected", "value": f"{len(filtered):,}", "note": "Current filter selection"},
    {"label": "Recorded cases", "value": f"{cases:,}", "note": "Hypertension = Yes"},
    {"label": "Within-cohort prevalence", "value": f"{100 * cases / len(filtered):.1f}%",
     "note": "Cases / selected patients"},
    {"label": "Age in view", "value": f"{int(filtered['Age'].min())}–{int(filtered['Age'].max())}",
     "note": "Years"},
])
st.caption("All four views use the selected cohort. Each chart excludes missing values only for the variables it needs.")

section("01", "How does prevalence vary by BMI category?",
        "Within-group hypertension prevalence; the label on each bar gives its denominator.")
bmi_col, bmi_order = FACTOR_OPTIONS["BMI category"]
bmi, bmi_available = prevalence_table(filtered, [bmi_col], [bmi_order])
bmi_plot = bmi.assign(
    Rate=bmi["Prevalence (%)"].where(bmi["Patients"] >= 30),
    Display=[f"{v:.1f}% · n={n:,}" if n >= 30 else f"n={n:,} · withheld"
             for v, n in zip(bmi["Prevalence (%)"], bmi["Patients"])],
)
bmi_chart = alt.Chart(bmi_plot).encode(
    y=alt.Y("BMI_Category:N", sort=bmi_order, title=None),
    tooltip=[alt.Tooltip("BMI_Category:N", title="BMI category"),
             alt.Tooltip("Display:N", title="Rate and sample")],
)
bmi_bars = bmi_chart.mark_bar(size=24, color=TEAL).encode(
    x=alt.X("Rate:Q", scale=alt.Scale(domain=[0, 100]),
            axis=alt.Axis(values=[0, 25, 50, 75, 100], labelExpr="datum.value + '%'"),
            title="Within-group prevalence (%)")
)
bmi_labels = bmi_chart.mark_text(align="left", dx=7, color=INK, fontSize=12).encode(
    x=alt.X("Rate:Q", scale=alt.Scale(domain=[0, 100])), text="Display:N"
)
left, right = st.columns(2)

with left:
    draw_pie_chart(
        filtered,
        "BMI_Category",
        "BMI category distribution",
    )

with right:
    st.markdown("### Hypertension prevalence by BMI")
    show_chart(bmi_bars + bmi_labels, 265)
table_alternative("BMI prevalence", bmi_plot[[bmi_col, "Patients", "Hypertension cases", "Rate"]].rename(
    columns={"Rate": "Displayed prevalence (%)"}
))
if (bmi["Patients"] < 30).any():
    st.caption("Groups with fewer than 30 patients have no displayed rate.")
valid_bmi = bmi.loc[bmi["Patients"] >= 30].sort_values("Prevalence (%)", ascending=False)
if not valid_bmi.empty:
    top = valid_bmi.iloc[0]
    finding(f"{top[bmi_col]} has the highest displayed prevalence ({top['Prevalence (%)']:.1f}%; n={int(top['Patients']):,}).",
            f"{len(bmi_available):,} patients have BMI data. Rates for groups with fewer than 30 patients are withheld. This comparison does not establish that BMI causes hypertension.")

section("02", "How is the selected cohort distributed by activity?",
        "Patient counts by recorded activity level, with case counts in the tooltip.")
activity_col, activity_order = FACTOR_OPTIONS["Physical activity"]
activity, activity_available = prevalence_table(filtered, [activity_col], [activity_order])
activity_chart = alt.Chart(activity).mark_bar(color=BLUE, size=35).encode(
    x=alt.X("Physical_Activity:N", sort=activity_order, title="Activity level", axis=alt.Axis(labelAngle=0)),
    y=alt.Y("Patients:Q", title="Patients"),
    tooltip=[alt.Tooltip("Physical_Activity:N", title="Activity level"),
             alt.Tooltip("Patients:Q", format=",d"),
             alt.Tooltip("Hypertension cases:Q", format=",d")],
)
activity_labels = alt.Chart(activity).mark_text(dy=-10, color=INK, fontSize=12).encode(
    x=alt.X("Physical_Activity:N", sort=activity_order),
    y="Patients:Q", text=alt.Text("Patients:Q", format=",d")
)

activity_left, activity_right = st.columns(2)

with activity_left:
    draw_pie_chart(
        filtered,
        "Physical_Activity",
        "Physical activity distribution",
    )

with activity_right:
    st.markdown("### Patients by activity level")
    show_chart(activity_chart + activity_labels, 280)

table_alternative("activity distribution", activity[[activity_col, "Patients", "Hypertension cases"]])
top_activity = activity.sort_values("Patients", ascending=False).iloc[0]
finding(f"{top_activity[activity_col]} is the largest recorded activity group ({int(top_activity['Patients']):,} patients).",
        f"All {len(activity_available):,} selected patients have an activity label. Counts describe group size, not hypertension risk.")

section("03", "How does prevalence change across age bands?",
        "Five-year age bands show the proportion of patients with a recorded hypertension label.")
age = age_summary(filtered)
age_visible = age.dropna(subset=["Prevalence (%)"])
if age_visible.empty:
    st.info("No age band has at least 30 patients under these filters.")
else:
    age_chart = alt.Chart(age_visible).mark_line(point=alt.OverlayMarkDef(size=55),
                                                  color=TEAL, strokeWidth=2.5).encode(
        x=alt.X("Age midpoint:Q", title="Age (years)", scale=alt.Scale(domain=[18, 90]), axis=alt.Axis(tickCount=9, format="d")),
        y=alt.Y("Prevalence (%):Q", title="Within-band prevalence (%)",
                scale=alt.Scale(domain=[0, 100]),
                axis=alt.Axis(values=[0, 25, 50, 75, 100], labelExpr="datum.value + '%'")),
        tooltip=[alt.Tooltip("Age_band:N", title="Age band"),
                 alt.Tooltip("Prevalence (%):Q", format=".1f"),
                 alt.Tooltip("Patients:Q", format=",d")],
    )
    show_chart(age_chart, 300)
    highest_age = age_visible.sort_values("Prevalence (%)", ascending=False).iloc[0]
    finding(f"The highest displayed rate is in ages {highest_age['Age_band']} ({highest_age['Prevalence (%)']:.1f}%; n={int(highest_age['Patients']):,}).",
            "Bands with fewer than 30 patients are omitted. A line connects age bands for readability; these records are cross-sectional, not a time trend.")
table_alternative("age-band prevalence", age[["Age_band", "Patients", "Cases", "Prevalence (%)"]])

section("04", "How do age and stress combine?",
        "Each cell shows within-cell prevalence and patient count; darker cells have higher recorded prevalence.")
age_col, age_order = FACTOR_OPTIONS["Age group"]
stress_col, stress_order = FACTOR_OPTIONS["Stress level"]
combined, combined_available = prevalence_table(
    filtered, [age_col, stress_col], [age_order, stress_order]
)
heat = combined.assign(
    Rate=combined["Prevalence (%)"].where(combined["Patients"] >= 30),
    Display=[f"{v:.1f}%" if n >= 30 else "Withheld" if n else "No data"
             for v, n in zip(combined["Prevalence (%)"], combined["Patients"])],
    Count=combined["Patients"].map(lambda n: f"n={n:,}"),
)
heat_base = alt.Chart(heat).encode(
    x=alt.X("Stress_Level:N", sort=stress_order, title="Stress level", axis=alt.Axis(labelAngle=0)),
    y=alt.Y("Age_Group:N", sort=age_order, title="Age group"),
    tooltip=[alt.Tooltip("Age_Group:N", title="Age group"),
             alt.Tooltip("Stress_Level:N", title="Stress level"),
             alt.Tooltip("Display:N", title="Prevalence"),
             alt.Tooltip("Patients:Q", format=",d")],
)
heat_cells = heat_base.mark_rect(stroke="white", strokeWidth=3).encode(
    color=alt.condition(
        "isValid(datum.Rate)",
        alt.Color("Rate:Q", scale=alt.Scale(domain=[0, 100], range=["#e5f3ef", "#08766b"]),
                  title="Prevalence (%)"),
        alt.value("#e8edf3"),
    )
)
heat_text = heat_base.mark_text(fontSize=12, fontWeight="bold", dy=-9).encode(
    text="Display:N", color=alt.condition("datum.Rate >= 91", alt.value("white"), alt.value("black"))
)
heat_count = heat_base.mark_text(fontSize=10, dy=11).encode(
    text="Count:N", color=alt.condition("datum.Rate >= 91", alt.value("white"), alt.value("black"))
)
show_chart(heat_cells + heat_text + heat_count, 270)
table_alternative("age and stress", heat[[age_col, stress_col, "Patients", "Rate"]].rename(
    columns={"Rate": "Displayed prevalence (%)"}
))
valid_heat = combined.loc[combined["Patients"] >= 30].sort_values("Prevalence (%)", ascending=False)
if not valid_heat.empty:
    top_heat = valid_heat.iloc[0]
    finding(f"The highest displayed cell is age {top_heat[age_col]} with {top_heat[stress_col].lower()} stress ({top_heat['Prevalence (%)']:.1f}%; n={int(top_heat['Patients']):,}).",
            f"{len(combined_available):,} selected patients have recorded stress. Missing stress is excluded; cells with fewer than 30 patients withhold their rates.")

export = pd.concat([
    bmi.rename(columns={bmi_col: "Group"}).assign(View="BMI prevalence"),
    activity.rename(columns={activity_col: "Group"}).assign(View="Activity distribution"),
    age.rename(columns={"Age_band": "Group", "Cases": "Hypertension cases"}).assign(View="Age-band prevalence"),
    combined.assign(Group=combined[age_col].astype(str) + " / " + combined[stress_col].astype(str),
                    View="Age × stress prevalence"),
], ignore_index=True)
export = export[["View", "Group", "Patients", "Hypertension cases", "Prevalence (%)"]]
export.loc[export["Patients"] < 30, "Prevalence (%)"] = pd.NA
st.download_button("Download chart summaries (CSV)", export.to_csv(index=False).encode("utf-8"),
                   file_name="hypertension-pattern-summaries.csv", mime="text/csv")
st.caption("Educational, descriptive analysis of the supplied dataset. Group comparisons do not establish causation or predict an individual's outcome.")
