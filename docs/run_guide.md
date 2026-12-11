# Reproduce and verify locally

From a fresh checkout using Python 3.13.14:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
python -m src.pipeline.run_full_pipeline
python -m streamlit run streamlit_app/app.py
```

The pipeline overwrites generated artifacts and trains the model. Use an isolated verification copy to protect existing reference outputs. `python -m src.pipeline.final_project_health_check` verifies current outputs without retraining. Use `python -m src.warehouse.load_processed_data_to_bigquery --validate-only` for local-only warehouse checks. The final acceptance JSON does not certify live BigQuery or Power BI. See [external verification](checkpoint5_dashboard_warehouse.md). Direct dependencies are pinned to the Windows installation; the full transitive baseline can be captured with `python -m pip freeze`. Fresh install and clean pipeline execution still need local confirmation.

## Power BI and GitHub

Preserve the original report. Make a copy, update CSV paths, replace DAX and check all five pages against executive KPIs. Save the refreshed copy separately. For GitHub, clone the existing repository into a new directory and transfer reviewed source files, then inspect git status and diff. Never force-push or copy credentials, virtual environments or generated data/model outputs. Publish an explicitly reviewed PBIX separately if desired.
