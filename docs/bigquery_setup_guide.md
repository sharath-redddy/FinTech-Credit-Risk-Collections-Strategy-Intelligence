# BigQuery setup

Follow [checkpoint 5 warehouse guide](checkpoint5_dashboard_warehouse.md). Use a dedicated sandbox project, enable the BigQuery API and authenticate with `gcloud auth application-default login`. Verify billing, IAM and dataset location.

```powershell
python -m src.warehouse.load_processed_data_to_bigquery --validate-only
python -m src.warehouse.load_processed_data_to_bigquery --project-id YOUR_PROJECT --location US --execute-sql
```

Replace YOUR_PROJECT with a sandbox project ID. The second command creates datasets, loads 19 validated CSV inputs and executes five SQL scripts including assertions. Populated tables are not overwritten by default; `--replace` truncates destination tables and is not an atomic migration. Local preflight is not evidence of cloud execution. No credentials are committed.
