# FinTech Credit Risk & Collections Strategy Intelligence

## Enterprise Credit Risk Analytics | Python, SQL, BigQuery, Machine Learning, Streamlit & Power BI

[![CrediSphere CI](https://github.com/sharath-redddy/FinTech-Credit-Risk-Collections-Strategy-Intelligence/actions/workflows/ci.yml/badge.svg)](https://github.com/sharath-redddy/FinTech-Credit-Risk-Collections-Strategy-Intelligence/actions/workflows/ci.yml)

* * *

## Project Overview

This project is an end-to-end FinTech Credit Risk & Collections Strategy Intelligence platform built for a fictional Indian digital lending company called CrediSphere Finance.

The solution helps credit risk, portfolio, and collections teams evaluate loan approval quality, monitor delinquency movement, estimate default probability, calculate expected credit loss, prioritize collections outreach, compare credit policy scenarios, and communicate portfolio risk through an executive Power BI dashboard.

The project combines synthetic fintech lending data generation, Python validation pipelines, analytics marts, machine learning, expected credit loss logic, collections strategy scoring, BigQuery warehouse scripts, Streamlit, and Power BI into one decision-focused credit risk analytics system.

* * *

## Business Problem

Digital lenders must grow loan disbursements while controlling credit losses, delinquency pressure, and collections cost.

CrediSphere Finance needs to answer:

- Which applicants and approved loans are most likely to default?
- Which products, states, channels, and risk bands create the highest expected loss?
- Which borrowers should collections teams contact first?
- How are loans moving between delinquency buckets over time?
- Which lending policy gives the best balance between approval growth and credit risk?
- How much portfolio exposure is concentrated in Critical and High model-risk loans?
- How can leadership monitor credit risk without relying only on static default counts?

This project solves those questions through a complete analytics and business intelligence workflow.

* * *

## Business Decision

How can CrediSphere balance lending growth with delinquency, exposure and responsible collections?

Monitor exposure-weighted PAR and loss concentrations; prioritize overdue eligible loans using a transparent heuristic. Keep high origination-risk loans under separate monitoring rather than automatically contacting them for collection. Eight counterfactual policy scenarios illustrate trade-offs; none satisfied every illustrative recommendation threshold in the verified run. No scenario is endorsed for live lending.

## Power BI Dashboard

The updated five-page [Power BI report](powerbi/CrediSphere_Credit_Risk_Dashboard.pbix) is published in this repository. Its screenshots show the revised report labels; independent DAX and refresh verification is not established by static images. See [refresh guide](docs/checkpoint5_dashboard_warehouse.md).

Open the dashboard here:

    powerbi/CrediSphere_Credit_Risk_Dashboard.pbix

### Dashboard Pages

1. Executive Credit Risk Command Center
2. Delinquency & Roll-Rate Intelligence
3. Default Risk & Expected Credit Loss
4. Collections Strategy Control Tower
5. Credit Policy Simulator & Responsible Lending

### Dashboard previews

All screenshots show the synthetic CrediSphere portfolio. The reporting cutoff is June 30, 2026.

#### 1. Executive Credit Risk Command Center
![Executive dashboard](docs/images/executive-command-center.png)

<details>
<summary>View the remaining four Power BI pages</summary>

#### 2. Delinquency & Roll-Rate Intelligence
![Delinquency dashboard](docs/images/delinquency-roll-rate.png)

#### 3. Default Risk & Expected Credit Loss
![Default risk dashboard](docs/images/default-risk-ecl.png)

#### 4. Collections Strategy Control Tower
![Collections dashboard](docs/images/collections-control-tower.png)

#### 5. Credit Policy Simulator & Responsible Lending
![Policy dashboard](docs/images/credit-policy-simulator.png)

</details>

### Dashboard Capabilities

The Power BI dashboard includes:

- Executive KPI cards for total loans, active loans, portfolio outstanding, default rate, PAR, and ECL
- Model risk-band distribution and expected credit loss by risk band
- State-level risk concentration
- Delinquency bucket movement and PAR trends
- Monthly roll-rate transition matrix
- Top 25 highest expected-loss loans
- Model-driver table using feature importance
- Collections priority work queue
- Recommended collections action analysis
- Credit policy scenario comparison
- Approval rate versus uncalibrated scenario risk proxy trade-off visual
- Projected revenue versus expected credit loss comparison
- Responsible lending guidance; detailed fairness and channel summaries are available in Streamlit

* * *

## Historical verified Windows results (before target-label correction)

Synthetic reporting cutoff: June 30, 2026. The following reference results were obtained during checkpoints 2–5 on Python 3.13.14. They are historical execution evidence, not guarantees for every environment.

| Metric | Reference result |
|---|---:|
| Customers / applications | 25,000 / 35,000 |
| Originated loans | 21,693 |
| Clean repayments / snapshots / collection actions | 103,944 / 131,263 / 40,828 |
| Clean records across eight tables | 358,638 |
| Eligible outstanding principal | ₹1,138,434,848.60 |
| Active plus defaulted loans | 14,896 |
| Cumulative default / write-off rate | 5.73% / 0.22% |
| Exposure-weighted PAR30 / PAR60 / PAR90 | 11.27% / 6.96% / 5.30% |
| Behavioral illustrative ECL | ₹154,805,168.28 |
| Origination-PD illustrative ECL | ₹24,205,730.44 |
| Flat daily loss benchmark | ₹68,306,090.92 |
| Realized principal write-offs | ₹2,211,483.32 |
| Comparable monthly transitions | 103,113 |
| Collections work queue | 4,046 |
| Raw quality checks | 91 PASS, 6 WARN, 0 FAIL |
| Automated tests / warehouse input contracts | 26 passed / 19 validated |

The six raw warnings reflect intentional duplicates and missing fields. Cleaned-data checks reported zero problematic NULLs. Clean-checkout execution subsequently passed in GitHub Actions; the owner subsequently supplied successful live BigQuery reconciliation output. See [verification record](docs/verification_record.md).

## What This Project Demonstrates

- Credit risk analytics
- Digital lending portfolio analysis
- Default-risk prediction
- Expected credit loss calculation
- Delinquency bucket analysis
- Roll-rate analytics
- Vintage analysis
- Collections prioritization
- Credit policy simulation
- Responsible lending monitoring
- Python data generation and validation
- SQL and BigQuery warehouse modeling
- Machine learning with scikit-learn
- Executive Power BI dashboard design
- Streamlit decision-assistant development
- Git and GitHub project documentation

* * *

## Architecture

```mermaid
flowchart TD
    A[Synthetic lending data] --> B[Raw CSV validation]
    B --> C[Cleaned lifecycle tables]
    C --> D[Risk and delinquency marts]
    C --> E[Six-month origination PD model]
    E --> F[Strategy and illustrative loss marts]
    D --> F
    F --> G[Executive KPIs and collections]
    C --> H[BigQuery staging and clean views]
    F --> I[BigQuery published marts]
    H --> J[Independent SQL portfolio KPIs]
    G --> K[Power BI dashboard]
    G --> L[Streamlit decision assistant]
    J --> M[SQL reconciliation]
    I --> M
```

The Python pipeline is the primary analytics implementation. BigQuery publishes its marts and independently calculates portfolio KPIs for reconciliation.

* * *

## Data Model

### Raw Data Sources

| Table | Purpose |
|---|---|
| customers | Customer demographic, employment, income, credit score, and acquisition-channel data |
| loan_applications | Application-level approval, rejection, underwriting, product, and requested amount data |
| loans | Approved loan portfolio with principal, interest rate, EMI, DPD, default, and write-off flags |
| repayment_transactions | Installment-level due dates, payment dates, paid amounts, late payments and missed payments |
| delinquency_snapshots | Monthly loan-level delinquency status, bucket movement, and outstanding balance |
| collections_actions | Collection attempts, channels, agents, promise-to-pay flags, outcomes, and recovered amounts |
| credit_policy_simulations | Approval-policy scenario outputs with approval rate, default rate, ECL, and revenue |
| daily_portfolio_metrics | Daily portfolio-level performance, PAR, recovery, revenue, and loss metrics |

### Core Analytical Table

`mart_credit_risk_strategy` contains one analytical row per approved loan and includes:

- Customer and loan segmentation
- Loan product and geography
- Current outstanding balance
- Days past due and delinquency bucket
- Historical default and write-off flags
- Model probability of default
- Model risk band
- Expected credit loss
- Loss severity classification
- Recommended strategy action
- High-value risk flag
- Risk ranking

* * *

## Credit Risk Metric Definitions

| Metric | Definition |
|---|---|
| Default / write-off rate | Cumulative event counts divided by all originated loans |
| PAR30/60/90 | Eligible outstanding principal at or above DPD threshold divided by all eligible outstanding principal |
| Origination PD | Probability of first simulated default within six calendar months of disbursement |
| Behavioral risk | Current heuristic risk proxy; not calibrated future PD |
| EAD proxy | Outstanding principal on active/defaulted loans; zero on closed/written-off loans |
| Illustrative ECL | Risk multiplier × fixed 60% LGD × eligible exposure |
| Collections priority | Bounded heuristic combining DPD, exposure and behavioral risk |
| Vintage | Fixed original cohort denominator; cumulative defaults through each eligible reporting month |
| Roll rate | Conditional transitions between consecutive calendar month-end snapshots |

See [risk methodology](docs/checkpoint3B_risk_analytics.md) for full definitions.

## Analytics Marts

The analytics layer produces the following marts:

| Mart | Purpose |
|---|---|
| mart_loan_risk_base | Base loan-level risk and delinquency mart |
| mart_default_risk_predictions | Origination PD and fixed probability bands |
| mart_credit_risk_strategy | Final strategy-ready loan risk and expected loss mart |
| mart_executive_kpis | One-row executive KPI summary |
| mart_risk_alerts | Business-friendly risk alerts and recommendations |
| mart_collections_work_queue | Prioritized collections queue with recommended next action |
| mart_roll_rate_monthly | Monthly delinquency transition matrix |
| mart_vintage_analysis | Vintage performance by origination cohort |
| mart_segment_performance | Segment-level portfolio risk and performance summary |
| mart_fairness_monitoring | Descriptive group-level monitoring |
| mart_collections_channel_performance | Synthetic contact and recovery attribution |

The final marts are saved in:

    data/marts/

* * *

## Machine Learning Model

The six-month target retains known defaults within the horizon, even for immature loans; only unknown outcomes are censored. Binary model training and fixed-horizon group comparisons use fully mature cohorts to avoid selectively including recent positive outcomes. Historical reference cohort: 21,693 loans, 10,927 mature (675 positive labels); the remaining 10,766 were immature, not necessarily censored under the corrected definition. Regenerate the validation manifest for current counts. Only 13 allowlisted origination features enter the model. Five-fold borrower-grouped evaluation has zero customer overlap; separate temporal evaluation uses 2,180 earlier mature training loans and 6,065 later test loans, with labels observable before the training cutoff. Nested grouped sigmoid calibration is fitted within training splits.

| Model | Grouped ROC-AUC | Temporal ROC-AUC | Temporal average precision | Temporal recall | Temporal Brier |
|---|---:|---:|---:|---:|---:|
| Baseline | 0.4999 | 0.5000 | 0.0613 | 0.0000 | 0.05758 |
| Logistic Regression | 0.7976 | 0.7868 | 0.2266 | 0.5323 | 0.05261 |
| Random Forest | 0.7900 | 0.7865 | 0.2362 | 0.5565 | 0.05283 |

Random Forest is the preselected primary architecture, not the winner of a test-set optimization. At illustrative threshold 0.10, temporal confusion counts are TN 4,745, FP 948, FN 165, TP 207. Fixed risk bands use 5%, 10% and 20% cutoffs. Mature loans receive retrospective borrower-grouped cross-fitted estimates; immature loans receive retrospective full-mature-cohort scores. Neither is a historical origination-time prediction. Grouping prevents borrower overlap but not training on later loans; out-of-time evaluation is the primary chronological assessment. Static customer attributes are synthetic origination proxies. See [model documentation](docs/model_documentation.md).

## Expected Credit Loss Framework

Behavioral illustrative ECL, origination-PD illustrative ECL, flat daily benchmark and realized principal write-offs are separate, non-additive measures. The common loss formula uses a fixed 60% LGD and eligible outstanding principal. The behavioral proxy has no validated prediction horizon; origination PD multiplied by current exposure is a hybrid illustration, not a current conditional PD. These calculations are not accounting-standard ECL or measured recovery forecasts.

## Collections Strategy

For overdue active/defaulted loans, priority = 40 × min(DPD/180,1) + 35 × min(exposure/200000,1) + 25 × behavioral proxy, bounded to 0–100. Recovery illustration is exposure × (1−LGD), capped at exposure. All contact history is cutoff-limited. Sensitivity analysis retained 95–96 of the top 100 under alternative weights. All simulated positive recovery attribution is to phone follow-up, not evidence of channel effectiveness.

## Credit Policy Simulator

Each of eight policies approves all applicants passing its credit score, DTI and loan-to-monthly-income rules at full requested exposure. Observed rejected applicants are not assigned invented observed outcomes. Approval coverage uses all applications; scenario risk is an uncalibrated proxy averaged over simulated approvals. Gross contractual interest assumes full amortizing repayment; contribution subtracts illustrative ECL, not funding, operating or other costs. It is not profit. No policy satisfied all recommendation thresholds in the reference run. See [business methodology](docs/checkpoint4_business_strategy.md).

## BigQuery Warehouse Design

The project includes SQL scripts for a BigQuery warehouse.

![Historical BigQuery query execution](docs/images/bigquery-historical-query.webp)

Historical execution evidence: the screenshot shows a successful portfolio KPI query and the four warehouse datasets. The screenshot predates the final upload; subsequent owner-supplied terminal output confirms all 19 tables loaded and all five SQL scripts completed, including validation assertions.

### BigQuery Layers

| Layer | Purpose |
|---|---|
| credit_risk_raw | Clean CSV uploads from local processed data |
| credit_risk_staging | Typed staging views |
| credit_risk_clean | Clean analytical warehouse views |
| credit_risk_marts | Published Python marts plus independently calculated SQL portfolio KPIs |

### SQL Scripts

| Folder | Purpose |
|---|---|
| sql/00_setup | Dataset creation |
| sql/01_staging | Staging views |
| sql/02_cleaning | Clean analytical views |
| sql/03_analytics_marts | Warehouse marts |
| sql/04_validation | Validation checks |

BigQuery setup guide:

    docs/bigquery_setup_guide.md

Upload command format:

    python -m src.warehouse.load_processed_data_to_bigquery --project-id YOUR_GCP_PROJECT_ID --location US --execute-sql

* * *

## Streamlit Strategy Assistant

The Streamlit app provides an interactive credit risk strategy assistant.

![Streamlit overview](docs/images/streamlit-overview.png)

The project owner confirmed that all tabs and filters work after local data regeneration.

Run it with:

    streamlit run streamlit_app/app.py

The app includes:

- Executive KPI summary
- Portfolio filters
- Risk alerts
- Top high-risk loans
- Collections priority queue
- Policy simulator
- Responsible lending metrics and global collections channel summaries

App file:

    streamlit_app/app.py

* * *

## Tech Stack

| Layer | Tools |
|---|---|
| Data Generation | Python, Pandas, NumPy, Faker |
| Data Validation | Python validation scripts |
| Data Processing | Python, Pandas |
| Analytics Engineering | Python marts, SQL |
| Cloud Warehouse | Google BigQuery SQL scripts |
| Machine Learning | Scikit-learn, Random Forest |
| BI Dashboard | Power BI |
| Interactive App | Streamlit |
| Documentation | Markdown |
| Version Control | Git, GitHub |

* * *

## Repository Structure

    FinTech-Credit-Risk-Collections-Strategy-Intelligence/
    |
    |-- data/
    |   |-- raw/
    |   |-- processed/
    |   |-- marts/
    |
    |-- docs/
    |   |-- architecture.md
    |   |-- bigquery_setup_guide.md
    |   |-- business_assumptions.md
    |   |-- business_recommendations.md
    |   |-- career_materials.md
    |   |-- data_dictionary.md
    |   |-- model_documentation.md
    |   |-- project_design_direction.md
    |   |-- responsible_lending_notes.md
    |   |-- run_guide.md
    |
    |-- models/
    |   |-- default_risk_model.pkl
    |
    |-- outputs/
    |   |-- reports/
    |
    |-- powerbi/
    |   |-- CrediSphere_Credit_Risk_Dashboard.pbix
    |
    |-- sql/
    |   |-- 00_setup/
    |   |-- 01_staging/
    |   |-- 02_cleaning/
    |   |-- 03_analytics_marts/
    |   |-- 04_validation/
    |
    |-- src/
    |   |-- analytics/
    |   |-- data_generation/
    |   |-- data_processing/
    |   |-- data_validation/
    |   |-- modeling/
    |   |-- pipeline/
    |   |-- warehouse/
    |
    |-- streamlit_app/
    |   |-- app.py
    |
    |-- README.md
    |-- requirements.txt
    |-- .gitignore

* * *

## Run Locally

From the repository root on Windows (Python 3.13.14):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
python -m src.pipeline.run_full_pipeline
python -m streamlit run streamlit_app/app.py
```

The full pipeline regenerates all synthetic data, model and marts, then runs the local acceptance gate including pytest. It overwrites generated local artifacts: use a separate verification copy to preserve reference outputs. To check existing outputs without retraining, run `python -m src.pipeline.final_project_health_check`. See [run guide](docs/run_guide.md).

## Data Quality Controls

Fail-fast raw validation, cleaned lifecycle reconciliation, unique identifiers, linked records, date rules, financial reconciliation, warehouse contracts and automated analytics/model tests. Test failures terminate the final pipeline. `outputs/reports/final_acceptance.json` is emitted only after the local acceptance gate passes.

## Source control and deliverables

Commit source, SQL, tests, dependency requirements and documentation. Generated CSVs, model binaries, report outputs and local environment files are ignored by default and regenerated locally. Keep the original PBIX and a refreshed copy separately; only the explicitly permitted dashboard path may be published after review. Never commit cloud credentials. A GitHub ZIP is not a Git checkout; clone the existing remote and copy reviewed source changes into the clone before committing, rather than initializing an unrelated history.

## Current project status

**Clean-checkout verification passed:** [GitHub Actions run #3](https://github.com/sharath-redddy/FinTech-Credit-Risk-Collections-Strategy-Intelligence/actions/runs/48800807216) on commit `17c9101` completed the full Python pipeline and acceptance tests. The owner subsequently reported successful Streamlit tab/filter checks and published an updated Power BI report in commit `27837cb`. The screenshots demonstrate rendered pages; DAX calculations are not independently certified. Latest cloud reconciliation is supported by owner-supplied execution logs.

The target-label correction, retrospective score terminology and associated fairness/test changes passed clean-checkout execution in CI. Historical metrics above are not new acceptance evidence. CI is configured to regenerate local outputs from checkout; cloud execution and Desktop refresh are separate checks.

- Checkpoints 2–4: local execution and integration tests verified.
- Checkpoint 5: 26 tests and 19 warehouse inputs verified; Streamlit startup and headline KPIs verified.
- Final integration: clean-checkout acceptance passed on commit 17c9101; updated PBIX is published and Streamlit interactions are owner-verified. Live BigQuery reconciliation passed per owner-supplied logs; independent Power BI measure review remains outstanding.

The updated Power BI commit `27837cb` also passed [GitHub Actions run #4](https://github.com/sharath-redddy/FinTech-Credit-Risk-Collections-Strategy-Intelligence/actions/runs/48806685835). Seven screenshots were published in commit `d268c0d`.

The owner confirmed the final BigQuery upload of 19 tables and execution of five SQL scripts on December 11, 2026. The validation script checks loan uniqueness, ECL, recovery bounds, Python/SQL KPI parity and roll-rate row sums. [CI run #8](https://github.com/sharath-redddy/FinTech-Credit-Risk-Collections-Strategy-Intelligence/actions/runs/48810703867) passed on commit `7e5628d`.

## Responsible Lending Note

This project uses synthetic data only.

Fairness checks are included for responsible monitoring practice and should not be presented as evidence of real-world bias.

Sensitive attributes should not be used as direct approval rules.

Any group-level difference should be treated as a monitoring signal that requires governance review, not as a final conclusion.

* * *

## Important Disclaimer

CrediSphere Finance is a fictional digital lending company.

All data in this repository is synthetically generated for portfolio and learning purposes.

This project does not represent real customers, real credit decisions, real loan policies, real lending outcomes, or real financial advice.
