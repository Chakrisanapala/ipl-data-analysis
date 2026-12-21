# CricIntel — IPL Cricket Analytics & Strategy Intelligence

> A full-stack historical IPL ball-by-ball analytics, phase-strategy, batter-vs-bowler matchup, DuckDB SQL, and time-aware win-prediction platform built with **FastAPI**, **DuckDB**, **SciPy**, **Scikit-learn**, and **React + TypeScript**.

---

## Problem Statement & Differentiation

T20 cricket strategy hinges on phase tempo (Powerplay vs. Middle vs. Death overs), venue chase bias, and individual batter-vs-bowler matchups. Rather than relying on static charts or synthetic coin-flip data, **CricIntel** ingests **295,732 official Cricsheet ball-by-ball deliveries** across **1,237+ IPL matches** to deliver:
- **Season & Phase Tempo Analytics:** Run rate, strike rate, dot-ball %, boundary %, and wicket frequency across Powerplay (1–6), Middle (7–15), and Death (16–20) overs.
- **Batter-vs-Bowler Matchup Engine:** Head-to-head balls faced, runs, dismissals, strike rate, and dot-ball % across overall and phase splits.
- **Venue & Statistical Hypothesis Lab:** Exact Binomial Test on chasing vs. defending win proportions and Kruskal-Wallis H-tests across match phases.
- **Time-Aware Chase Win ML:** Chronological season-split (`2007–2022` train / `2023–2026` test) predicting 2nd-innings chase win probability after Over 6 without future target leakage.
- **Sandboxed DuckDB SQL Workspace:** Read-only `SELECT`/`WITH` queries over `deliveries` and `matches` tables.

*(Differentiated from `royal-edge-cricket-intelligence`, which focuses on IPL 2027 auction valuation and BPRI/BOWPRI pressure rankings.)*

---

## Observed Results (Official Cricsheet IPL Open Data)

- **Scale:** `295,732` deliveries across `1,237` two-innings matches (`401,738` total runs, `15,779` sixes, `34,447` fours)
- **Avg 1st Innings Score:** `168.9` | **Chasing Win Rate (Decided Matches):** `53.4%` (`652/1,221`, Exact Binomial `p = 0.0189`)
- **Phase Scoring Rates:**
  - **Powerplay (1–6):** `8.09` RPO (`46.2%` dot-ball rate, `20.4%` boundary rate)
  - **Middle (7–15):** `7.95` RPO (`31.8%` dot-ball rate, `14.3%` boundary rate)
  - **Death (16–20):** `10.06` RPO (`167.7` strike rate, `11.9` balls/wicket)
- **Time-Aware Chase Win ML (Train: `2007–2022`, `948` matches | Test: `2023–2026`, `289` matches):**
  - **Logistic Regression (Baseline):** **ROC-AUC `0.8518`**, Accuracy `72.32%`, F1 `0.6875`, Brier `0.1726`
  - **Random Forest:** ROC-AUC `0.8373`, Accuracy `74.74%`, F1 `0.7402`, Brier `0.1710`

---

## Dataset & License

- **Source:** [Cricsheet.org IPL CSV2](https://cricsheet.org/downloads/ipl_csv2.zip) (fetched locally via `scripts/download_dataset.py`; raw CSV excluded from Git).
- **License:** Open Data Commons Attribution / ODbL (Cricsheet).

---

## Setup & Execution (Windows)

```powershell
git clone https://github.com/Chakrisanapala/ipl-data-analysis.git
cd ipl-data-analysis
.\scripts\setup.ps1
.\scripts\run_app.ps1
```
Open **http://127.0.0.1:8000** in your browser.

---

## Testing

```powershell
.\.venv\Scripts\ruff.exe check backend tests
.\.venv\Scripts\pytest.exe -v
cd frontend && npm run build
```

See [docs/INTERVIEW_GUIDE.md](docs/INTERVIEW_GUIDE.md) for architecture and interview talking points.
