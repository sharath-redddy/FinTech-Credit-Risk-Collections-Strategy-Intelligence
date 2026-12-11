# Project architecture

Synthetic customers/applications → shared loan lifecycle → repayments, snapshots, collections and historical daily metrics → raw validation → cleaning → base analytics → grouped and temporal origination model → strategy marts and KPIs → fairness/channel summaries.

BigQuery publishes the cleaned inputs and Python marts, then independently aggregates SQL portfolio KPIs and asserts parity. Streamlit consumes local validated marts. Power BI consumes refreshed CSVs using documented measures and appropriate dimensions. All branches share fixed reporting cutoff and explicit exposure definitions. See [run guide](run_guide.md) and [warehouse/dashboard guide](checkpoint5_dashboard_warehouse.md).
