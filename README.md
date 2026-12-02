# Hypertension Analytics (CMP7005)

An educational Streamlit dashboard and analysis notebook for a 5,000-record hypertension dataset. The dashboard shows descriptive prevalence and group comparisons; it does not diagnose or predict an individual's condition.

## Run locally

Install Python 3.11 or newer, then install the packages used by the notebook and app:

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

Open the **Diagrams** page from the sidebar or the link above the dashboard tabs. It explains the data pipeline, the research-question map and the limits of interpreting observational charts. Its counts come from the local CSV.

## Project files

- `CMP7005_Hypertension_Analysis.ipynb` — data understanding, preprocessing, feature engineering, statistical analysis and written interpretation.
- `hypertension_dataset_5000.csv` — original source data, preserved without edits.
- `preprocessing.py` — reusable preparation, filtering and prevalence calculations.
- `app.py` — data overview and interactive comparison dashboard.
- `pages/1_Diagrams.py` — study diagrams and interpretation guide.
- `dashboard.css` and `.streamlit/config.toml` — shared visual style.

## Verify

```bash
python -m unittest discover -s tests -v
```

The notebook contains AI-assisted working-draft interpretation and submission placeholders. Review and rewrite those sections in your own words, check every cited source and access date, and complete the AI acknowledgement before submitting.
