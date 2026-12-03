"""Two-tab educational dashboard for exploring the hypertension dataset."""

from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from chart_theme import BLUE, INK, SMALL, TEAL, show_chart
from population_filters import render_population_filters
from ui import render_kpis, render_shell
from preprocessing import (
    COMPARISON_OPTIONS,
    FACTOR_OPTIONS,
    load_data,
    missing_report,
    prevalence_table,
)


st.set_page_config(page_title="Hypertension patterns", page_icon="🩺", layout="wide")
st.html(Path(__file__).with_name("dashboard.css"))

SCALE = alt.Scale(domain=[0, 100], nice=False)
PERCENT_AXIS = alt.Axis(values=[0, 25, 50, 75, 100], labelExpr="datum.value + '%'")
GROUP_LABELS = {
    column: label for label, (column, _) in FACTOR_OPTIONS.items()
}


@st.cache_data
def read_project_data():
    """Load and prepare the CSV once, then reuse it across filter changes."""
    return load_data()


def draw_distribution(data, column, label, color):
    """Chart the same 15 equal-width bins as the original histogram."""
    counts, edges = np.histogram(data[column].dropna(), bins=15)
    bins = pd.DataFrame({"Start": edges[:-1], "End": edges[1:], "Patients": counts})
    chart = alt.Chart(bins).mark_bar(color=color, stroke="white", strokeWidth=1).encode(
        x=alt.X("Start:Q", title=label, scale=alt.Scale(zero=False, nice=False),
                axis=alt.Axis(grid=False, tickCount=alt.ExprRef(expr="max(4, floor(width / 52))"))),
        x2="End:Q",
        y=alt.Y("Patients:Q", title="Patients", axis=alt.Axis(tickCount=4, format="d")),
        y2=alt.datum(0),
        tooltip=[
            alt.Tooltip("Start:Q", title="Bin start", format=".2f"),
            alt.Tooltip("End:Q", title="Bin end", format=".2f"),
            alt.Tooltip("Patients:Q", format=",d"),
        ],
    )
    show_chart(chart, 229)
    return bins


def draw_prevalence(summary, column, order, label):
    """Show each group on a fixed prevalence scale, with a direct sample label."""
    data = summary.assign(
        Group=summary[column].astype(str),
        Rate=summary["Prevalence (%)"],
        Small=summary["Small group (<30)"],
        LabelPosition=summary["Prevalence (%)"].fillna(0),
    )
    data["Display"] = [
        f"{rate:.1f}% · n={count:,}" + (" *" if small else "")
        if count else "No patients"
        for rate, count, small in zip(data["Rate"], data["Patients"], data["Small"])
    ]
    base = alt.Chart(data).encode(
        y=alt.Y("Group:N", sort=order, title=None, axis=alt.Axis(labelLimit=190)),
        tooltip=[
            alt.Tooltip("Group:N", title=label),
            alt.Tooltip("Rate:Q", title="Prevalence (%)", format=".1f"),
            alt.Tooltip("Patients:Q", format=",d"),
            alt.Tooltip("Hypertension cases:Q", format=",d"),
        ],
    )
    bars = base.mark_bar(size=15, cornerRadiusEnd=3).encode(
        x=alt.X("Rate:Q", scale=SCALE, axis=PERCENT_AXIS, title="Within-group prevalence"),
        color=alt.condition("datum.Small", alt.value(SMALL), alt.value(BLUE)),
    )
    labels = base.encode(
        x=alt.X("LabelPosition:Q", scale=SCALE, axis=PERCENT_AXIS,
                title="Within-group prevalence"),
        text="Display:N",
    )
    outside = labels.transform_filter("datum.LabelPosition < 60").mark_text(
        align="left", dx=6, color=INK, fontSize=11,
    )
    inside = labels.transform_filter("datum.LabelPosition >= 60").mark_text(
        align="right", dx=-6, fontSize=11,
    ).encode(color=alt.condition("datum.Small", alt.value(INK), alt.value("white")))
    show_chart(bars + outside + inside, max(148, len(order) * 56))
    if data["Small"].any():
        st.caption("* Fewer than 30 patients")


def draw_combination(summary, first, first_order, second, second_order):
    """Keep suppressed rates out of the chart and its tooltips."""
    data = pd.DataFrame({
        "First": summary[first].astype(str),
        "Second": summary[second].astype(str),
        "Patients": summary["Patients"],
        "Rate": summary["Prevalence (%)"].where(summary["Patients"] >= 30),
    })
    data["Value"] = [
        f"{rate:.1f}%" if pd.notna(rate) else "Withheld" if count else "No data"
        for rate, count in zip(data["Rate"], data["Patients"])
    ]
    data["Count"] = data["Patients"].map(lambda count: f"n={count:,}")
    # Keep placeholder cells in the scale domain without putting their rates back.
    data["ColorRate"] = data["Rate"].fillna(0)

    base = alt.Chart(data).encode(
        x=alt.X("Second:N", sort=second_order, title=GROUP_LABELS[second],
                axis=alt.Axis(labelAngle=-25, labelLimit=78)),
        y=alt.Y("First:N", sort=first_order, title=GROUP_LABELS[first],
                axis=alt.Axis(labelLimit=80)),
        tooltip=[
            alt.Tooltip("First:N", title=GROUP_LABELS[first]),
            alt.Tooltip("Second:N", title=GROUP_LABELS[second]),
            alt.Tooltip("Value:N", title="Prevalence"),
            alt.Tooltip("Patients:Q", format=",d"),
        ],
    )
    cells = base.mark_rect(stroke="white", strokeWidth=2, cornerRadius=4).encode(
        color=alt.condition(
            "isValid(datum.Rate)",
            alt.Color("ColorRate:Q", title="Prevalence (%)",
                      scale=alt.Scale(domain=[0, 100], range=["#eef3ff", "#214db3"], interpolate="rgb"),
                      legend=alt.Legend(orient="bottom", direction="horizontal",
                                        gradientLength=120, values=[0, 25, 50, 75, 100])),
            alt.value("#e9eef5"),
        )
    )
    # The RGB ramp reaches the black/white contrast crossover at about 77%.
    label_color = alt.condition("isValid(datum.Rate) && datum.Rate >= 77",
                                alt.value("white"), alt.value("black"))
    values = base.mark_text(dy=-8, fontSize=11, fontWeight="bold").encode(
        text="Value:N", color=label_color,
    )
    counts = base.mark_text(dy=9, fontSize=10).encode(text="Count:N", color=label_color)
    show_chart(cells + values + counts, 128 + len(first_order) * 47)


def show_table(data, *, height="auto", row_height=None):
    config = {
        column: st.column_config.Column(column.replace("_", " "))
        for column in data.columns if "_" in column
    }
    for column in ("Patients", "Hypertension cases", "Missing patients"):
        if column in data:
            config[column] = st.column_config.NumberColumn(column, format="localized")
    if "Prevalence (%)" in data:
        config["Prevalence (%)"] = st.column_config.NumberColumn(
            "Prevalence (%)", format="%.2f%%"
        )
    st.dataframe(data, hide_index=True, width="stretch", height=height,
                 row_height=row_height, column_config=config)


def show_coverage(filtered, analysed, columns):
    """Explain how many patients contribute to the visible comparison."""
    excluded = len(filtered) - len(analysed)
    coverage = (
        f"Selected population: {len(filtered):,} · "
        f"Available for comparison: {len(analysed):,} · "
        f"Excluded for missing or unknown values: {excluded:,}"
    )
    details = []
    for column in columns:
        if column in ("Stress_Level", "Salt_Intake", "Alcohol_Consumption"):
            details.append(
                f"Unrecorded {GROUP_LABELS[column].lower()}: "
                f"{(filtered[column] == 'Unknown').sum():,}"
            )
        else:
            details.append(f"Missing {column.replace('_', ' ').lower()}: "
                           f"{filtered[column].isna().sum():,}")
    st.caption(coverage + "  \n" + " · ".join(details))


raw, prepared = read_project_data()

render_shell(
    active="Overview",
    eyebrow="STUDY OVERVIEW",
    title="Hypertension at a glance",
    description="A descriptive view of 5,000 supplied patient records. Explore recorded prevalence, cohort composition and data quality before comparing groups.",
)

overview_tab, interactive_tab = st.tabs(["Data Overview", "Interactive Visualisation"])

with overview_tab:
    total = len(prepared)
    cases = int((prepared["Hypertension"] == "Yes").sum())
    prevalence = cases / total

    st.markdown("## Patient population")
    render_kpis([
        {"label": "Recorded prevalence", "value": f"{prevalence:.1%}",
         "note": f"{cases:,} cases among {total:,} patients",
         "help": "Recorded hypertension labels divided by all patients in this dataset."},
        {"label": "Patient records", "value": f"{total:,}",
         "note": "Supplied study cohort"},
        {"label": "Mean age", "value": f"{prepared['Age'].mean():.1f}",
         "note": "Years"},
        {"label": "Mean BMI", "value": f"{prepared['BMI'].mean():.1f}",
         "note": "kg/m²"},
    ])
    st.caption("Prevalence describes this dataset, not a population-wide estimate.")

    with st.container(key="overview-panels"):
        age_panel, bmi_panel, composition = st.columns([1, 1, 0.9])
        with age_panel:
            with st.container(key="panel-age"):
                st.markdown("### Age distribution")
                age_bins = draw_distribution(prepared, "Age", "Age (years)", BLUE)
                with st.expander("Data table · age distribution"):
                    st.table(age_bins.rename(columns={"Start": "From age", "End": "To age"}))
        with bmi_panel:
            with st.container(key="panel-bmi"):
                st.markdown("### BMI distribution")
                bmi_bins = draw_distribution(prepared, "BMI", "BMI (kg/m²)", TEAL)
                with st.expander("Data table · BMI distribution"):
                    st.table(bmi_bins.rename(columns={"Start": "From BMI", "End": "To BMI"}))
        with composition:
            with st.container(key="panel-demographics"):
                st.markdown("### Cohort composition")
                st.markdown("**Recorded gender**")
                gender_counts = prepared["Gender"].value_counts().rename_axis("Gender").reset_index(name="Patients")
                show_table(gender_counts, row_height=27)
                st.markdown("**Age groups**")
                age_counts = prepared["Age_Group"].value_counts(sort=False).rename_axis("Age group").reset_index(name="Patients")
                show_table(age_counts, row_height=27)

    with st.container(key="panel-quality"):
        st.markdown("### Data quality and preparation")
        st.write("Missing values in the original CSV are shown below. Numeric measurements were not imputed; each comparison uses available cases. Missing stress, salt and alcohol categories are retained as 'Unknown' in the prepared copy.")
        show_table(missing_report(raw))
        st.caption(
            f"Unrecorded stress: {(prepared['Stress_Level'] == 'Unknown').sum():,} · "
            f"Unrecorded alcohol: {(prepared['Alcohol_Consumption'] == 'Unknown').sum():,} · "
            f"Unrecorded salt intake: {(prepared['Salt_Intake'] == 'Unknown').sum():,}. "
            "The original CSV and its measurement units are preserved."
        )

with interactive_tab:
    st.markdown("## Compare recorded groups")
    filtered, _ = render_population_filters(prepared, key_prefix="dashboard")
    if not filtered.empty:
        with st.container(key="analysis-controls"):
            st.html('<div class="analysis-control-heading"><span>VIEW SETTINGS</span><strong>Choose the comparison</strong></div>')
            view_col, factor_col = st.columns([1, 1.15])
            with view_col:
                view = st.radio("Comparison view", ["One factor", "Combined patterns"], horizontal=True)
            with factor_col:
                if view == "One factor":
                    factor = st.selectbox("Factor to explore", list(FACTOR_OPTIONS))
                else:
                    comparison = st.selectbox("Combined comparison", list(COMPARISON_OPTIONS))

    if filtered.empty:
        st.warning("No patients match these filters. Broaden one or more selections, or use Reset filters.")
    else:
        if view == "One factor":
            column, order = FACTOR_OPTIONS[factor]
            summary, analysed = prevalence_table(filtered, [column], [order])
            comparison_title = f"Prevalence by {factor.lower()}"
            compared_columns = [column]
        else:
            first, first_order, second, second_order = COMPARISON_OPTIONS[comparison]
            summary, analysed = prevalence_table(filtered, [first, second], [first_order, second_order])
            comparison_title = comparison
            compared_columns = [first, second]

        with st.container(key="analysis-coverage"):
            matching, coverage_info = st.columns([1, 3])
            with matching:
                st.metric("Patients matching filters", f"{len(filtered):,}")
            with coverage_info:
                show_coverage(filtered, analysed, compared_columns)
        with st.container(key="analysis-grid"):
            chart_column, table_column = st.columns([1.18, 1])
            with chart_column:
                with st.container(key="panel-comparison"):
                    st.markdown(f"### {comparison_title}")
                    if view == "One factor":
                        draw_prevalence(summary, column, order, factor)
                    else:
                        draw_combination(summary, first, first_order, second, second_order)
            with table_column:
                with st.container(key="panel-results"):
                    st.markdown("### Group results")
                    st.caption("Each percentage uses the patient count in its own group.")
                    show_table(summary, height=min(420, 36 + 35 * len(summary)))

        small_count = int(summary["Small group (<30)"].sum())
        if small_count:
            st.warning(
                f"{small_count} displayed group(s) have fewer than 30 patients. "
                "Their percentages can change substantially with a few records; "
                "empty groups have no prevalence estimate."
            )
        st.caption("These are descriptive associations. Filtering does not establish an independent effect or causation. Blood-pressure measurements are not used as independent comparison factors.")
