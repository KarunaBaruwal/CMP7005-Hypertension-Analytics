"""Shared, accessible cohort controls for the Streamlit analysis pages."""

import math

import streamlit as st

from preprocessing import filter_population


ACTIVITIES = ["Sedentary", "Light", "Moderate", "Active"]
STRESS_LEVELS = ["Low", "Moderate", "High", "Very High", "Unknown"]
SMOKING_STATUSES = ["Never", "Former", "Current"]
GENDERS = ["Female", "Male"]


def _remember_filter(widget_key, storage_key):
    """Store a filter outside Streamlit's page-specific widget lifecycle."""
    st.session_state[storage_key] = st.session_state[widget_key]


def render_population_filters(data, *, key_prefix):
    """Render seven cohort inputs and return the selected rows and active labels."""
    bmi_limits = (
        float(math.floor(data["BMI"].min())),
        float(math.ceil(data["BMI"].max())),
    )
    names = ("age", "bmi", "gender", "activity", "stress", "smoking", "family")
    keys = [f"{key_prefix}_{name}" for name in names]
    storage_keys = [f"cohort_{name}" for name in names]
    restored = [storage_key in st.session_state for storage_key in storage_keys]
    for widget_key, storage_key in zip(keys, storage_keys):
        if storage_key in st.session_state:
            st.session_state[widget_key] = st.session_state[storage_key]
    with st.container(key="population-filters"):
        intro, action = st.columns([4, 1], vertical_alignment="center")
        with intro:
            st.html("""
            <div class="cohort-heading">
              <span>COHORT BUILDER / 07 INPUTS</span>
              <h2>Shape the patient population</h2>
              <p>Every selection updates the charts. Blank activity, stress and smoking fields include all values.</p>
            </div>
            """)
        with action:
            if st.button("Reset filters", key=f"{key_prefix}_reset", use_container_width=True):
                for key in [*keys, *storage_keys]:
                    st.session_state.pop(key, None)
                st.rerun()

        with st.container(key="filter-primary"):
            age_col, bmi_col, gender_col = st.columns([1.2, 1.2, 1])
            with age_col:
                ages = st.slider("Age range (years)", 18, 90,
                                 None if restored[0] else (18, 90), key=keys[0],
                                 on_change=_remember_filter, args=(keys[0], storage_keys[0]))
            with bmi_col:
                bmi = st.slider("BMI range (kg/m²)", bmi_limits[0], bmi_limits[1],
                                None if restored[1] else bmi_limits, step=0.5, format="%.1f", key=keys[1],
                                on_change=_remember_filter, args=(keys[1], storage_keys[1]))
            with gender_col:
                genders = st.multiselect("Recorded gender", GENDERS,
                                         default=None if restored[2] else GENDERS, key=keys[2],
                                         on_change=_remember_filter, args=(keys[2], storage_keys[2]))
        with st.container(key="filter-secondary"):
            activity_col, stress_col, smoking_col, family_col = st.columns(4)
            with activity_col:
                activities = st.multiselect("Physical activity", ACTIVITIES,
                                            placeholder="All activity levels", key=keys[3],
                                            on_change=_remember_filter, args=(keys[3], storage_keys[3]))
            with stress_col:
                stress = st.multiselect("Stress level", STRESS_LEVELS,
                                        placeholder="All stress levels", key=keys[4],
                                        format_func=lambda value: "Not recorded" if value == "Unknown" else value,
                                        on_change=_remember_filter, args=(keys[4], storage_keys[4]))
            with smoking_col:
                smoking = st.multiselect("Smoking status", SMOKING_STATUSES,
                                         placeholder="All smoking statuses", key=keys[5],
                                         on_change=_remember_filter, args=(keys[5], storage_keys[5]))
            with family_col:
                family = st.selectbox("Family history", ["Any", "Yes", "No"],
                                      index=None if restored[6] else 0,
                                      key=keys[6], on_change=_remember_filter,
                                      args=(keys[6], storage_keys[6]))

        active = []
        if ages != (18, 90):
            active.append("age")
        if bmi != bmi_limits:
            active.append("BMI")
        if set(genders) != set(GENDERS):
            active.append("gender")
        if activities:
            active.append("activity")
        if stress:
            active.append("stress")
        if smoking:
            active.append("smoking")
        if family != "Any":
            active.append("family history")

        selected = filter_population(
            data, ages, genders, bmi_range=bmi,
            activities=activities or None, stress_levels=stress or None,
            smoking_statuses=smoking or None,
            family_history=None if family == "Any" else family,
        )
        st.caption(
            f"{len(selected):,} of {len(data):,} patients selected · "
            + (f"Active filters: {', '.join(active)}" if active else "All patients included")
        )
    return selected, active
