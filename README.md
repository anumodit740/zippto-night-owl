<div align="center">

# 🌙 Zippto Night Owl

### Are late-night orders making or losing money?

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![DuckDB](https://img.shields.io/badge/DuckDB-Analytics-FFF000?logo=duckdb&logoColor=black)](https://duckdb.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Power BI](https://img.shields.io/badge/Power_BI-Star_Schema-F2C811?logo=powerbi&logoColor=black)](powerbi/)
[![Tests](https://img.shields.io/badge/Tests-82_passed-2EA44F)](tests/)

**India AI Open · Round 2: Data Analyst (Gen AI)**

A reproducible decision-intelligence platform that turns messy delivery data into **city-level CFO decisions** for Zippto's 00:00–04:00 delivery window.

[📊 Key Findings](#-key-findings) · [🧭 Dashboard](#-dashboard) · [🏗️ Architecture](#%EF%B8%8F-architecture) · [🚀 Quick Start](#-quick-start) · [📚 Documentation](#-documentation)

</div>

---

## 🎯 Executive Answer

> **Zippto's night window is losing money.**
>
> Since launch, night orders lost **₹6.32 lakh over 8 weeks** — a contribution margin of **−₹21.52 per order** — while day orders earned **+₹97.17 per order**.

### 💡 Recommendation

<table>
<tr>
<td width="33%" align="center">

### ₹25

**Delivery fee for everyone**

</td>
<td width="33%" align="center">

### 4 stores

**Keep in Bengaluru**

</td>
<td width="33%" align="center">

### 3 / 2 / 2

**Pilot Mumbai / Hyderabad / Gurugram**

</td>
</tr>
</table>

**Modelled base case:** **+₹1.70 lakh** in 8-week night contribution margin, with a scenario range of **−₹2.08 lakh to +₹4.48 lakh**.

> [!IMPORTANT]
> The result is a modelled, hypothetical decision. Demand retention remains uncertain and each consolidation should be piloted.

## 📦 Quick Links

| Resource | Details |
|:--|:--|
| 📊 Live dashboard | *Not deployed yet — see [deployment guide](docs/DEPLOYMENT.md)* |
| 📄 [Final report](reports/Zippto_Night_Owl_Final_Report.pdf) | PDF report with the CFO memo |
| 📝 [One-page CFO memo](docs/CFO_MEMO.md) | [PDF version](reports/Zippto_Night_Owl_CFO_Memo.pdf) |
| 🔢 [12 answers with SQL](docs/ANSWERS.md) | Queries, outputs and interpretation |
| 📈 [Recommendations](docs/BUSINESS_RECOMMENDATIONS.md) | City decisions and 30 / 60 / 90-day plan |
| ✅ [Readiness report](FINAL_READINESS_REPORT.md) | What is verified and what remains to be checked |

---

## ✨ What This Project Includes

| 🧩 Component | 🔍 Capability |
|:--|:--|
| **CFO Control Tower** | 15-page interactive decision dashboard |
| **AI CFO Copilot** | Guarded, read-only, offline-safe data assistant |
| **Experiment analysis** | ITT, bootstrap, CUPED, novelty, HTE and contamination checks |
| **Forecasting** | 8 models, rolling-origin backtesting and uncertainty intervals |
| **What-if simulator** | Fees, store counts, demand retention and segment scenarios |
| **City intelligence** | Expand / Optimize / Maintain / Restrict recommendations |
| **Power BI layer** | 17-table star schema, validated DAX and design specification |
| **Quality framework** | Independent pandas and SQL pipelines with 27 matching checks |

---

## 📊 Key Findings

### 1️⃣ Fixed store cost is the core problem

A night order earns **₹48.71 before store cost**. Each store-night costs ₹2,300; with 32.7 average orders, that adds **₹70.23 per order**.

- **Break-even:** 47 orders per store-night
- **Stores below break-even:** 15 of 16

### 2️⃣ Hyderabad and Gurugram drive most of the loss

| City | Night CM / order | Night stores | Finding |
|:--|--:|--:|:--|
| 🔴 Hyderabad | −₹52.14 | 8 | 84% of loss combined with Gurugram |
| 🔴 Gurugram | −₹50.65 | 4 | 84% of loss combined with Hyderabad |
| 🟡 Mumbai | −₹9.41 | 2 | Needs a 3-store pilot |
| 🟢 Bengaluru | −₹1.77 | 2 | ₹25 fee and 4 stores becomes profitable |

### 3️⃣ The experiment is valid, but the lift fades

- ✅ No sample-ratio mismatch: **p = 0.34**
- ✅ Experimental arms were balanced
- 📈 Initial lift: **+14.85%** with 95% CI **10.0–19.7%**
- 📉 Lift fell from roughly **+32%** in weeks 9–10 to **+3.7%** in weeks 15–16
- 💸 Free delivery would need a **66% lift** to pay for itself

### 4️⃣ Night operations are not less efficient on service quality

| Metric | Night | Day |
|:--|--:|--:|
| On-time delivery | **80.31%** | 66.58% |
| Average order value | ₹475.08 | ₹575.30 |
| Refund rate | 2.72% | **1.81%** |

### 5️⃣ Cleaning materially changes the answer

- 30% of rows are UTC-stamped
- 102,224 UTC rows require timezone conversion
- 3,702 duplicate rows were removed
- 3,490 “night orders” appear before night delivery existed when UTC is left unconverted
- Unconverted data makes night contribution margin look like **−₹33.33 per order** instead of **−₹21.52**

> [!NOTE]
> Day margin is incremental: the cost sheet assigns no fixed cost to day operations, so **+₹97.17** is not fully loaded day profit.

---

## 🔢 The 12 Answers

| # | Answer |
|--:|:--|
| 1 | **316,981** delivered orders |
| 2 | Net GMV: Bengaluru **₹3.21 crore** · Mumbai **₹2.92 crore** · Gurugram **₹1.70 crore** · Hyderabad **₹1.68 crore** |
| 3 | Night share **16.89%** — 29,343 / 173,726 |
| 4 | AOV: night **₹475.08** · day **₹575.30** |
| 5 | On-time: night **80.31%** · day **66.58%** |
| 6 | CM / order: night **−₹21.52** · day **+₹97.17** |
| 7 | Lowest night margin: Hyderabad at **−₹52.14 / order** |
| 8 | Night repeat rate **85.72%** — 7,687 / 8,968 |
| 9 | Refund rate: night **2.72%** · day **1.81%** |
| 10 | **3,702** duplicate rows removed |
| 11 | **102,224** UTC rows |
| 12 | Night orders / assigned user: free **0.7467** vs control **0.6501** — **+14.85%** |

Each answer is produced independently by SQL and Python, and **all 27 checks agree**.

---

## 🖼️ Dashboard

<div align="center">

| | |
|:--:|:--:|
| ![CFO Control Tower](docs/screenshots/01_cfo_control_tower.png) | ![Executive Overview](docs/screenshots/02_executive_overview.png) |
| **CFO Control Tower** | **Executive Overview** |
| ![Profitability Intelligence](docs/screenshots/05_profitability_intelligence.png) | ![Experiment Analysis](docs/screenshots/10_experiment.png) |
| **Profitability Intelligence** | **Experiment Analysis** |
| ![What-if Simulator](docs/screenshots/11_whatif.png) | ![Demand Forecast](docs/screenshots/12_forecast.png) |
| **What-if Simulator** | **Demand Forecast** |
| ![Customer Intelligence](docs/screenshots/08_customer_intelligence.png) | ![Ask the Data](docs/screenshots/15_ask_the_data.png) |
| **Customer Intelligence** | **Ask the Data — AI CFO Copilot** |

</div>

**15 dashboard pages** cover control tower, executive overview, night vs day, city profitability, profitability intelligence, hourly economics, customer behaviour and retention, customer intelligence, delivery performance, experiments, what-if analysis, forecasts, data quality, metrics and Ask the Data.

- 🎛️ Filters: city, date, week, hour band, night/day, experiment group, store and cohort
- 📥 CSV export on every table
- 🔗 Deep links: `?page=experiment`
- 🖥️ Full page guide: [Dashboard documentation](docs/DASHBOARD.md)

---

## 🏗️ Architecture

```text
data/raw/  ─ immutable source + SHA-256 manifest
     │
     ├── src/cleaning/ ──► processed Parquet + complete row audit
     ├── sql/           ──► independent DuckDB cleaning + Q01–Q12
     ├── src/economics/ ──► order P&L, 16-store × 56-night grid, sensitivity
     ├── src/metrics/   ──► cross-engine metric checks
     ├── src/experiments/─► ITT, uncertainty, CUPED, HTE and contamination
     ├── src/forecasting/─► 8 models + rolling backtests + intervals
     ├── src/decision/  ──► city action and confidence recommendations
     ├── src/validation/─► 24 checks that stop the pipeline on failure
     ├── powerbi/       ──► 17-table star schema + DAX + 71 checks
     ├── ai_assistant/  ──► policy gate + SQL guard + read-only DuckDB + eval
     ├── src/reporting/ ──► charts, PDF report and CFO memo
     └── dashboard/app.py► Streamlit + Plotly bundle, 15 pages
```

<details>
<summary><strong>📦 Technology stack</strong></summary>

- **Language:** Python 3.11
- **Data:** pandas, Parquet, DuckDB
- **Statistics:** SciPy, statsmodels
- **Dashboard:** Streamlit, Plotly
- **SQL:** sqlglot
- **AI:** Anthropic SDK, optional
- **Reporting:** matplotlib, ReportLab
- **Testing:** pytest

</details>

More: [Architecture](docs/ARCHITECTURE.md) · [Data lineage](docs/DATA_LINEAGE.md)

---

## 🚀 Quick Start

### 1. Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Rebuild the analysis

```bash
python src/ingestion/download_raw.py   # Downloads the official dataset to data/raw/
python run_all.py                      # 23 pipeline steps; ~80 seconds
```

### 3. Run validation and dashboard

```bash
python -m pytest -q                    # 82 tests
streamlit run app.py                   # Interactive dashboard
python scripts/smoke_dashboard.py      # Validates every Streamlit page
python scripts/verify_fresh_clone.py   # Fresh-clone hygiene and smoke validation
```

### Optional: enable live AI mode

```bash
cp .env.example .env
```

Set `ANTHROPIC_API_KEY` in `.env`, the environment or Streamlit secrets.

> [!TIP]
> The dashboard needs no raw data. It reads the committed 16 MB bundle in `dashboard/data/`. On a fresh clone, 26 raw-data tests are skipped; the remaining 56 tests run normally.

> [!NOTE]
> Without an API key, **Ask the Data** runs in a clearly labelled offline mode using vetted SQL answers. No key is stored in the repository.

---

## 📚 Documentation

| Area | Documents |
|:--|:--|
| 🧹 Data | [Data dictionary](docs/DATA_DICTIONARY.md) · [Data audit](docs/DATA_AUDIT.md) |
| 🔢 Metrics | [12 SQL answers](docs/ANSWERS.md) · [Metric definitions](docs/METRICS.md) |
| 🧪 Experiment | [Methodology](docs/EXPERIMENT_METHODOLOGY.md) |
| 🤖 AI | [Judgment log](docs/AI_JUDGMENT.md) |
| 💼 Business | [Recommendations](docs/BUSINESS_RECOMMENDATIONS.md) · [CFO memo](docs/CFO_MEMO.md) |
| 🧯 Governance | [Red-team review](docs/RED_TEAM_REVIEW.md) |
| 🖥️ Dashboard | [Dashboard guide](docs/DASHBOARD.md) |
| 🔌 BI | [Power BI](powerbi/) · [Platform evaluation](docs/BI_PLATFORM_EVALUATION.md) |
| 🎤 Presentation | [Presentation](docs/PRESENTATION.md) · [Judge Q&A](docs/JUDGE_QA.md) |
| ✅ Readiness | [Rubric mapping](docs/RUBRIC_MAPPING.md) · [Final readiness](FINAL_READINESS_REPORT.md) |

---

## ⚠️ Limitations

- Only 8 weeks of data were available; the experiment had not reached a steady state.
- The cost sheet has no fixed cost for day operations, so day margin is incremental rather than fully loaded.
- Store consolidation assumes 90% demand retention and is profitable only above city-specific thresholds: Mumbai 76%, Hyderabad 85%, Gurugram 89%.
- Only ₹0 vs ₹25 was randomised; higher fees are extrapolated.
- Headline contribution margin follows the official definition and does not deduct refunds; refund-adjusted views are reported separately.
- Live LLM mode is tested with mocked model responses; the 41-question evaluation runs offline.
- A Power BI `.pbix` is not included because Power BI Desktop was unavailable. The star schema, DAX and design are specified and validated in [`powerbi/`](powerbi/).

For the complete list, see **Section 15** of the [final report](reports/Zippto_Night_Owl_Final_Report.pdf).

---

## 👨‍💻 Project Maintainer

<div align="center">

<a href="https://github.com/anumodit740">
  <img src="https://github.com/anumodit740.png" width="120" alt="Anumodit Shukla" style="border-radius:50%;" />
</a>

### Anumodit Shukla

**Project Maintainer**

Project Maintenance · Publishing · Deployment · Updates

[![GitHub](https://img.shields.io/badge/GitHub-anumodit740-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/anumodit740)

</div>

AI-assisted development using Claude Code is documented in the [AI Judgment Log](docs/AI_JUDGMENT.md).

---

<div align="center">

**🌙 Built to turn night-loss decisions into evidence, not assumptions.**

**Maintained by [Anumodit Shukla](https://github.com/anumodit740)**

[![Back to top](https://img.shields.io/badge/Back_to_top-↑-1F6FEB)](#-zippto-night-owl)

</div>
