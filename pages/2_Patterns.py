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
    summary = labelled.groupby("Age_band", observed=True).agg(
        Patients=("HTN_Flag", "size"), Cases=("HTN_Flag", "sum")
    ).reset_index()
    summary["Prevalence (%)"] = (100 * summary["Cases"] / summary["Patients"]).where(
        summary["Patients"] >= 30
    ).round(2)
    midpoints = dict(zip(AGE_LABELS, [
        (a + b - 1) / 2 for a, b in zip(AGE_EDGES[:-1], AGE_EDGES[1:])
    ]))
    summary["Age midpoint"] = summary["Age_band"].astype(str).map(midpoints)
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

    counts["Percentage"] = counts["Patients"] / counts["Patients"].sum() * 100
    counts["Share"] = counts["Percentage"].map(lambda value: f"{value:.1f}%")
    counts["Legend"] = counts["Category"] + " · " + counts["Share"]

    chart = alt.Chart(counts).mark_arc(
        innerRadius=55,
        outerRadius=100,
        stroke="white",
        strokeWidth=2,
    ).encode(
        theta=alt.Theta("Patients:Q"),
        color=alt.Color(
            "Legend:N",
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
                columns=2,
            ),
        ),
        tooltip=[
            alt.Tooltip("Category:N"),
            alt.Tooltip("Patients:Q", format=",d"),
            alt.Tooltip("Share:N", title="Share of selected patients"),
        ],
    )

    st.markdown(f"### {title}")

    show_chart(chart, 280)

    table_alternative(
        title,
        counts[["Category", "Share", "Patients"]],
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
st.caption("Views use the selected cohort unless the full-dataset age view is turned on. Each chart excludes missing values only for the variables it needs.")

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
        "Share of selected patients by recorded activity level; patient and case counts remain in the tooltip.")
activity_col, activity_order = FACTOR_OPTIONS["Physical activity"]
activity, activity_available = prevalence_table(filtered, [activity_col], [activity_order])
activity["Share (%)"] = 100 * activity["Patients"] / len(activity_available)
activity["Share label"] = activity["Share (%)"].map(lambda value: f"{value:.1f}%")
activity_chart = alt.Chart(activity).mark_bar(color=BLUE, size=35).encode(
    x=alt.X("Physical_Activity:N", sort=activity_order, title="Activity level", axis=alt.Axis(labelAngle=0)),
    y=alt.Y("Share (%):Q", title="Share of selected patients (%)",
            scale=alt.Scale(domain=[0, 100]),
            axis=alt.Axis(values=[0, 25, 50, 75, 100], labelExpr="datum.value + '%'")),
    tooltip=[alt.Tooltip("Physical_Activity:N", title="Activity level"),
             alt.Tooltip("Share label:N", title="Share"),
             alt.Tooltip("Patients:Q", format=",d"),
             alt.Tooltip("Hypertension cases:Q", format=",d")],
)
activity_labels = alt.Chart(activity).mark_text(dy=-10, color=INK, fontSize=12).encode(
    x=alt.X("Physical_Activity:N", sort=activity_order),
    y="Share (%):Q", text="Share label:N"
)

activity_left, activity_right = st.columns(2)

with activity_left:
    draw_pie_chart(
        filtered,
        "Physical_Activity",
        "Physical activity distribution",
    )

with activity_right:
    st.markdown("### Share by activity level")
    show_chart(activity_chart + activity_labels, 280)

table_alternative("activity distribution", activity[[activity_col, "Share label", "Patients", "Hypertension cases"]].rename(
    columns={"Share label": "Share of selected patients"}
))
top_activity = activity.sort_values("Patients", ascending=False).iloc[0]
finding(f"{top_activity[activity_col]} is the largest recorded activity group ({top_activity['Share label']} of selected patients).",
        f"The percentage uses all {len(activity_available):,} selected patients with an activity label. It describes group size, not hypertension risk.")

section("03", "How does prevalence change across age bands?",
        "Five-year age bands show the proportion of patients with a recorded hypertension label.")
show_all_ages = st.toggle("Show all ages in the full dataset", key="patterns_all_ages",
                          help="The age chart and its table will use all 5,000 records; the other views keep the selected cohort.")
age_data = data if show_all_ages else filtered
age = age_summary(age_data)
scope = "full dataset" if show_all_ages else "selected cohort"
st.caption(f"Age view: {scope} · {len(age_data):,} patients · ages {age_data['Age'].min():.1f}–{age_data['Age'].max():.1f} years.")
if not show_all_ages and len(filtered) < len(data):
    st.caption("Age bands absent from this table have no patients after the current filters; they do not have 0% prevalence. Turn on the full-dataset view to see all ages.")
age_visible = age.dropna(subset=["Prevalence (%)"])
if age_visible.empty:
    st.info(f"No age band has at least 30 patients in the {scope}.")
else:
    age_domain = ([18, 90] if show_all_ages else [
        max(18, age_visible["Age midpoint"].min() - 3),
        min(90, age_visible["Age midpoint"].max() + 3),
    ])
    age_chart = alt.Chart(age_visible).mark_line(point=alt.OverlayMarkDef(size=55),
                                                  color=TEAL, strokeWidth=2.5).encode(
        x=alt.X("Age midpoint:Q", title="Age (years)",
                scale=alt.Scale(domain=age_domain),
                axis=alt.Axis(tickCount=9, format="d")),
        y=alt.Y("Prevalence (%):Q", title="Within-band prevalence (%)",
                scale=alt.Scale(domain=[0, 100]),
                axis=alt.Axis(values=[0, 25, 50, 75, 100], labelExpr="datum.value + '%'")),
        tooltip=[alt.Tooltip("Age_band:N", title="Age band"),
                 alt.Tooltip("Prevalence (%):Q", format=".1f"),
                 alt.Tooltip("Patients:Q", format=",d")],
    )
    show_chart(age_chart, 300)
    highest_age = age_visible.sort_values("Prevalence (%)", ascending=False).iloc[0]
    finding(f"The highest displayed rate in the {scope} is at ages {highest_age['Age_band']} ({highest_age['Prevalence (%)']:.1f}%; n={int(highest_age['Patients']):,}).",
            "Bands with fewer than 30 patients are omitted from the line. A line connects age bands for readability; these records are cross-sectional, not a time trend.")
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
heat = heat.loc[heat.groupby(age_col, observed=True)["Patients"].transform("sum") > 0].copy()
st.caption("Age groups with no patients under the current filters are omitted. A cell marked ‘No data’ has no patients; ‘Withheld’ means fewer than 30 patients.")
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
table_alternative("age and stress", heat.loc[heat["Patients"] > 0, [age_col, stress_col, "Patients", "Rate"]].rename(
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
    age.rename(columns={"Age_band": "Group", "Cases": "Hypertension cases"}).assign(View=f"Age-band prevalence ({scope})"),
    combined.loc[combined["Patients"] > 0].assign(
        Group=lambda frame: frame[age_col].astype(str) + " / " + frame[stress_col].astype(str),
        View="Age × stress prevalence",
    ),
], ignore_index=True)
export = export[["View", "Group", "Patients", "Hypertension cases", "Prevalence (%)"]]
export.loc[export["Patients"] < 30, "Prevalence (%)"] = pd.NA
st.download_button("Download chart summaries (CSV)", export.to_csv(index=False).encode("utf-8"),
                   file_name="hypertension-pattern-summaries.csv", mime="text/csv")
st.caption("Educational, descriptive analysis of the supplied dataset. Group comparisons do not establish causation or predict an individual's outcome.")
