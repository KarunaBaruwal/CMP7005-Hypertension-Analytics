"""Data preparation and reusable summaries for the Streamlit application.

The feature boundaries match the main notebook. The original CSV is never edited.
"""

from pathlib import Path

import numpy as np
import pandas as pd


DATA_PATH = Path(__file__).with_name("hypertension_dataset_5000.csv")
SMALL_GROUP_N = 30

FACTOR_OPTIONS = {
    "Age group": ("Age_Group", ["18-39", "40-59", "60+"]),
    "BMI category": ("BMI_Category", ["Underweight", "Healthy weight", "Overweight", "Obesity"]),
    "Stress level": ("Stress_Level", ["Low", "Moderate", "High", "Very High"]),
    "Short sleep (<7 hours)": ("Short_Sleep_Flag", ["No", "Yes"]),
    "Waist risk category": ("Waist_Risk_Category", ["Low", "High", "Very high"]),
    "Physical activity": ("Physical_Activity", ["Sedentary", "Light", "Moderate", "Active"]),
    "Family history": ("Family_History_HTN", ["No", "Yes"]),
    "Smoking status": ("Smoking_Status", ["Never", "Former", "Current"]),
    "Salt intake": ("Salt_Intake", ["Low", "Normal", "High", "Very High"]),
    "Alcohol consumption": ("Alcohol_Consumption", ["Occasional", "Moderate", "Heavy"]),
    "Fasting glucose band": ("Fasting_Glucose_Band", ["Below 100", "100 to <126", "126 or above"]),
    "Cholesterol band": ("Cholesterol_Band", ["Desirable", "Borderline high (200 to <240)", "High"]),
    "Recorded gender": ("Gender", ["Female", "Male"]),
}

COMPARISON_OPTIONS = {
    "Stress within age groups": ("Age_Group", FACTOR_OPTIONS["Age group"][1],
                                 "Stress_Level", FACTOR_OPTIONS["Stress level"][1]),
    "Activity within age groups": ("Age_Group", FACTOR_OPTIONS["Age group"][1],
                                   "Physical_Activity", FACTOR_OPTIONS["Physical activity"][1]),
    "BMI with activity": ("BMI_Category", FACTOR_OPTIONS["BMI category"][1],
                          "Physical_Activity", FACTOR_OPTIONS["Physical activity"][1]),
    "Short sleep with stress": ("Short_Sleep_Flag", FACTOR_OPTIONS["Short sleep (<7 hours)"][1],
                                "Stress_Level", FACTOR_OPTIONS["Stress level"][1]),
    "Stress within gender groups": ("Gender", FACTOR_OPTIONS["Recorded gender"][1],
                                    "Stress_Level", FACTOR_OPTIONS["Stress level"][1]),
    "Smoking within activity groups": ("Physical_Activity", FACTOR_OPTIONS["Physical activity"][1],
                                       "Smoking_Status", FACTOR_OPTIONS["Smoking status"][1]),
    "Family history within BMI groups": ("BMI_Category", FACTOR_OPTIONS["BMI category"][1],
                                         "Family_History_HTN", FACTOR_OPTIONS["Family history"][1]),
    "Glucose within age groups": ("Age_Group", FACTOR_OPTIONS["Age group"][1],
                                  "Fasting_Glucose_Band", FACTOR_OPTIONS["Fasting glucose band"][1]),
    "Salt intake within stress groups": ("Stress_Level", FACTOR_OPTIONS["Stress level"][1],
                                         "Salt_Intake", FACTOR_OPTIONS["Salt intake"][1]),
}


def classify_waist_risk(waist_cm, gender):
    """Apply the notebook's gender-specific waist categories; keep missing values."""
    if pd.isna(waist_cm) or pd.isna(gender):
        return pd.NA
    if gender == "Male":
        if waist_cm < 94:
            return "Low"
        if waist_cm <= 102:
            return "High"
        return "Very high"
    if gender == "Female":
        if waist_cm < 80:
            return "Low"
        if waist_cm <= 88:
            return "High"
        return "Very high"
    return pd.NA


def prepare_data(raw):
    """Copy the CSV data and reproduce all seven notebook features and target encoding."""
    data = raw.copy()
    for column in ["Alcohol_Consumption", "Stress_Level", "Salt_Intake"]:
        data[column] = data[column].fillna("Unknown")

    labels = set(data["Hypertension"].dropna().unique())
    if labels != {"No", "Yes"} or data["Hypertension"].isna().any():
        raise ValueError("Hypertension must contain only recorded Yes/No labels.")
    data["HTN_Flag"] = data["Hypertension"].map({"No": 0, "Yes": 1})

    data["Age_Group"] = pd.cut(
        data["Age"], bins=[18, 40, 60, np.inf],
        labels=["18-39", "40-59", "60+"], right=False, include_lowest=True
    )
    data["BMI_Category"] = pd.cut(
        data["BMI"], bins=[-np.inf, 18.5, 25, 30, np.inf],
        labels=["Underweight", "Healthy weight", "Overweight", "Obesity"], right=False
    )
    data["Waist_Risk_Category"] = data.apply(
        lambda row: classify_waist_risk(row["Waist_Circumference_cm"], row["Gender"]),
        axis=1,
    )
    data["Short_Sleep_Flag"] = data["Sleep_Hours"].apply(
        lambda hours: pd.NA if pd.isna(hours) else int(hours < 7)
    ).astype("Int64")
    data["Fasting_Glucose_Band"] = pd.cut(
        data["Fasting_Glucose_mg_dL"], bins=[-np.inf, 100, 126, np.inf],
        labels=["Below 100", "100 to <126", "126 or above"], right=False
    )
    data["Cholesterol_Band"] = pd.cut(
        data["Cholesterol_mg_dL"], bins=[-np.inf, 200, 240, np.inf],
        labels=["Desirable", "Borderline high (200 to <240)", "High"], right=False
    )
    data["Pulse_Pressure"] = data["Systolic_BP_mmHg"] - data["Diastolic_BP_mmHg"]
    return data


def load_data(path=DATA_PATH):
    """Read the original CSV and return both raw and prepared copies."""
    raw = pd.read_csv(path)
    return raw, prepare_data(raw)


def filter_population(
    data, age_range, genders, *, bmi_range=None, activities=None,
    stress_levels=None, smoking_statuses=None, family_history=None,
):
    """Select patient rows from the visible cohort filters."""
    minimum_age, maximum_age = age_range
    selected = data.loc[
        data["Age"].between(minimum_age, maximum_age)
        & data["Gender"].isin(genders)
    ].copy()
    if bmi_range is not None:
        selected = selected.loc[selected["BMI"].between(*bmi_range)]
    if activities is not None:
        selected = selected.loc[selected["Physical_Activity"].isin(activities)]
    if stress_levels is not None:
        selected = selected.loc[selected["Stress_Level"].isin(stress_levels)]
    if smoking_statuses is not None:
        selected = selected.loc[selected["Smoking_Status"].isin(smoking_statuses)]
    if family_history is not None:
        selected = selected.loc[selected["Family_History_HTN"] == family_history]
    return selected.copy()


def comparison_data(data, columns):
    """Use available cases and exclude unrecorded categories from comparisons."""
    available = data.dropna(subset=[*columns, "Hypertension"]).copy()
    for column in ("Stress_Level", "Salt_Intake", "Alcohol_Consumption"):
        if column in columns:
            available = available.loc[available[column] != "Unknown"].copy()
    return available


def display_groups(data, column):
    """Use readable short-sleep labels without changing the prepared dataframe."""
    if column == "Short_Sleep_Flag":
        return data[column].map({0: "No", 1: "Yes"})
    return data[column].astype("object")


def prevalence_table(data, columns, orders):
    """Count cases and calculate prevalence within every selected group combination."""
    available = comparison_data(data, columns)
    labelled = available.copy()
    for column in columns:
        labelled[column] = display_groups(available, column)

    rows = []
    if len(columns) == 1:
        combinations = [(value,) for value in orders[0]]
    else:
        combinations = [(left, right) for left in orders[0] for right in orders[1]]

    for combination in combinations:
        members = labelled
        for column, value in zip(columns, combination):
            members = members.loc[members[column] == value]
        total = len(members)
        cases = int((members["Hypertension"] == "Yes").sum())
        row = dict(zip(columns, combination))
        row.update({
            "Patients": total,
            "Hypertension cases": cases,
            "Prevalence (%)": round(100 * cases / total, 2) if total else float("nan"),
            "Small group (<30)": total < SMALL_GROUP_N,
        })
        rows.append(row)

    summary = pd.DataFrame(rows)
    if summary["Patients"].sum() != len(available):
        raise ValueError("Displayed groups do not account for every available patient.")
    return summary, available


def missing_report(raw):
    """Show missing values in the original file before Unknown labels are added."""
    report = raw.isna().sum().rename("Missing patients").to_frame()
    report["Missing (%)"] = (100 * report["Missing patients"] / len(raw)).round(2)
    return report.loc[report["Missing patients"] > 0].reset_index(names="Source variable")
