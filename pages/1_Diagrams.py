"""Visual guide to the dataset, analyses, and interpretation boundaries."""

from pathlib import Path

import streamlit as st

from preprocessing import COMPARISON_OPTIONS, load_data, missing_report
from ui import render_shell


st.set_page_config(page_title="Diagrams · Hypertension Analytics", page_icon="🩺", layout="wide")
st.html(Path(__file__).resolve().parents[1].joinpath("dashboard.css"))


@st.cache_data
def page_data():
    return load_data()


raw, prepared = page_data()
total = len(raw)
cases = int(prepared["HTN_Flag"].sum())
missing = missing_report(raw)
missing_fields = len(missing)
max_missing = int(missing["Missing patients"].max())
stress_available = int((prepared["Stress_Level"] != "Unknown").sum())
sleep_stress_available = int((
    (prepared["Stress_Level"] != "Unknown") & prepared["Sleep_Hours"].notna()
).sum())

render_shell(
    active="Study methods",
    eyebrow="STUDY METHODS",
    title="From records to interpretation",
    description="A visual account of how the source data becomes descriptive group comparisons, and where the limits of those comparisons begin.",
)

st.html(f"""
<section class="diagram-section" aria-labelledby="pipeline-heading">
  <div class="diagram-heading"><span class="diagram-index">01 / DATA FLOW</span>
    <h2 id="pipeline-heading">From source records to group comparisons</h2>
    <p>Each stage keeps the original CSV intact. The number of available patients changes with the variables in the comparison.</p>
  </div>
  <ol class="diagram-flow">
    <li><span class="diagram-step">INPUT</span><strong>Original CSV</strong>
      <span>{total:,} patient rows · {len(raw.columns)} source variables</span></li>
    <li><span class="diagram-step">CHECK</span><strong>Data understanding</strong>
      <span>Types, ranges and missingness · {missing_fields} fields contain gaps</span></li>
    <li><span class="diagram-step">PREPARE</span><strong>Analysis copy</strong>
      <span>Retain missing numeric values · label missing categorical entries Unknown</span></li>
    <li><span class="diagram-step">DERIVE</span><strong>Seven features</strong>
      <span>Age, BMI, waist, sleep, glucose, cholesterol and pulse pressure</span></li>
    <li><span class="diagram-step">COMPARE</span><strong>Available cases</strong>
      <span>Within-group cases ÷ patients · report each denominator</span></li>
  </ol>
  <p class="diagram-note">Largest source gap: {max_missing:,} rows in one field. Missing values are excluded only where that field is needed.</p>
</section>
""")

st.html(f"""
<section class="diagram-section" aria-labelledby="analysis-heading">
  <div class="diagram-heading"><span class="diagram-index">02 / ANALYSIS MAP</span>
    <h2 id="analysis-heading">How the research questions connect</h2>
    <p>The outcome is the recorded Hypertension Yes/No label. These branches show descriptive comparisons in the notebook and dashboard.</p>
  </div>
  <div class="diagram-map">
    <div class="diagram-outcome"><span>RECORDED OUTCOME</span><strong>Hypertension</strong>
      <small>{cases:,} Yes labels / {total:,} patients · {cases / total:.0%} in this file</small></div>
    <div class="diagram-branches" role="list" aria-label="Research question branches">
      <div role="listitem"><span>01</span><strong>Stress level</strong><small>Recorded groups · n={stress_available:,}</small></div>
      <div role="listitem"><span>02</span><strong>Age</strong><small>Three descriptive age bands</small></div>
      <div role="listitem"><span>03</span><strong>Body size</strong><small>BMI and waist risk categories</small></div>
      <div role="listitem"><span>04</span><strong>Sleep</strong><small>Recorded hours and &lt;7 h flag</small></div>
    </div>
    <div class="diagram-synthesis"><strong>Combined views</strong>
      <span>{len(COMPARISON_OPTIONS)} comparison choices, including stress × age, activity × age, BMI × activity and sleep × stress</span>
      <small>Sleep × stress uses {sleep_stress_available:,} complete records.</small></div>
  </div>
</section>
""")

st.html("""
<section class="diagram-section" aria-labelledby="workflow-heading">
  <div class="diagram-heading"><span class="diagram-index">03 / ANALYTICAL WORKFLOW</span>
    <h2 id="workflow-heading">How a comparison becomes a finding</h2>
    <p>The same path is used when a reader changes cohort filters or selects another research question.</p>
  </div>
  <ol class="diagram-flow workflow-flow" aria-label="Five analytical workflow stages">
    <li><span class="diagram-step">SELECT</span><strong>Choose a cohort</strong>
      <span>Age, BMI, gender, activity, stress, smoking and family-history filters define the selected patients.</span></li>
    <li><span class="diagram-step">CHECK</span><strong>Count available records</strong>
      <span>Exclude missing values only where the chosen variables require them; report the denominator.</span></li>
    <li><span class="diagram-step">GROUP</span><strong>Calculate prevalence</strong>
      <span>Recorded Yes labels divided by patients within each displayed group.</span></li>
    <li><span class="diagram-step">REVIEW</span><strong>Flag small groups</strong>
      <span>Mark groups below 30; combined heatmap cells withhold their rate.</span></li>
    <li><span class="diagram-step">INTERPRET</span><strong>Describe the pattern</strong>
      <span>Read results as observational comparisons, with no causal or individual prediction claim.</span></li>
  </ol>
</section>
""")

st.html("""
<section class="diagram-section" aria-labelledby="boundary-heading">
  <div class="diagram-heading"><span class="diagram-index">04 / INTERPRETATION</span>
    <h2 id="boundary-heading">What a chart can and cannot establish</h2>
    <p>Use this path when describing findings in the report or discussing them with a clinical audience.</p>
  </div>
  <ol class="diagram-interpretation">
    <li><span>1</span><div><strong>Read the rate with its denominator</strong><p>A prevalence percentage describes the patients in that exact displayed group.</p></div></li>
    <li><span>2</span><div><strong>Check missing and small groups</strong><p>Unknown stress is not a stress level. Groups below 30 patients need extra caution.</p></div></li>
    <li><span>3</span><div><strong>Compare patterns, not causes</strong><p>Age and other characteristics can differ between groups; the comparisons are observational.</p></div></li>
    <li><span>4</span><div><strong>Keep the blood-pressure label separate</strong><p>The supplied hypertension label tracks blood-pressure readings, so those readings are not independent risk factors here.</p></div></li>
  </ol>
</section>
""")

st.caption("Diagram values are calculated from the local CSV when the page loads. Clinical thresholds and methods are documented in the notebook.")
