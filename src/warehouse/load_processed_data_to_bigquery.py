"""Publish validated CSV contracts; no cloud calls during local preflight."""
import argparse, json, re
from pathlib import Path
import pandas as pd
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
SCHEMAS = json.loads(Path(__file__).with_name("warehouse_schema.json").read_text())
def preflight(root=ROOT):
    results = {}
    for name, spec in SCHEMAS.items():
        path = root / "data" / spec["folder"] / (name + ".csv")
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
        if list(df.columns) != [c for c,t in spec["fields"]] or df.empty:
            raise ValueError(f"Missing rows or schema mismatch: {path}")
        for c,t in spec["fields"]:
            v = df.loc[df[c].ne(""),c]
            if t in ("INT64", "FLOAT64"):
                n = pd.to_numeric(v, errors="raise")
                if not np.isfinite(n).all() or (t == "INT64" and not np.equal(n, np.floor(n)).all()):
                    raise ValueError(f"Invalid numeric values: {name}.{c}")
            elif t == "DATE":
                pd.to_datetime(v, format="%Y-%m-%d", errors="raise")
        results[name] = len(df)
    return results

def main():
    p=argparse.ArgumentParser();p.add_argument("--project-id");p.add_argument("--location",default="US");p.add_argument("--replace",action="store_true");p.add_argument("--validate-only",action="store_true");p.add_argument("--execute-sql",action="store_true")
    a=p.parse_args(); counts=preflight();print(json.dumps(counts,indent=2))
    if a.validate_only: return
    if not a.project_id or not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]",a.project_id): p.error("Valid --project-id required")
    if not re.fullmatch(r"[A-Za-z0-9-]+",a.location): p.error("Invalid location")
    from google.cloud import bigquery
    client=bigquery.Client(project=a.project_id,location=a.location)
    for dataset in ("credit_risk_raw", "credit_risk_staging", "credit_risk_clean", "credit_risk_marts"):
        d=bigquery.Dataset(f"{a.project_id}.{dataset}");d.location=a.location
        existing=client.create_dataset(d,exists_ok=True)
        if existing.location.lower()!=a.location.lower(): raise ValueError("Dataset location mismatch")
    for name,spec in SCHEMAS.items():
        path=ROOT/"data"/spec["folder"]/(name+".csv")
        table=f"{a.project_id}.credit_risk_raw.{name}"
        # Convert integral CSV representations (e.g. 1.0) to canonical integers.
        df=pd.read_csv(path,dtype=str,keep_default_na=False)
        for c,t in spec["fields"]:
            if t=="INT64": df[c]=df[c].map(lambda x: str(int(float(x))) if x else "")
        import io
        payload=io.BytesIO(df.to_csv(index=False).encode("utf-8"))
        config=bigquery.LoadJobConfig(schema=[bigquery.SchemaField(c,t) for c,t in spec["fields"]],skip_leading_rows=1,source_format="CSV",write_disposition="WRITE_TRUNCATE" if a.replace else "WRITE_EMPTY",allow_quoted_newlines=True)
        client.load_table_from_file(payload,table,job_config=config,location=a.location).result()
        if client.get_table(table).num_rows!=counts[name]: raise RuntimeError(f"Row count mismatch: {table}")
        print("Loaded",table,counts[name])
    if a.execute_sql:
        for path in sorted((ROOT/"sql").glob("*/*.sql")):
            sql=path.read_text(encoding="utf-8-sig").replace("YOUR_GCP_PROJECT_ID",a.project_id).replace("YOUR_BQ_LOCATION",a.location)
            client.query(sql,location=a.location).result();print("Executed",path.name)
if __name__=="__main__":main()
