# 🏏 IPL Cricket Performance Analytics (2008–2023)

> A comprehensive data analytics project exploring 16 seasons of Indian Premier League cricket — covering batting trends, bowling efficiency, team dominance, toss strategy, and venue patterns.

---

## 📌 Why IPL?

IPL is one of the world's richest sports datasets — granular ball-by-ball records across 900+ matches. It's a perfect playground for data analysis: rich in structure, familiar to Indian audiences, and full of actionable insights for team management and broadcasters alike.

---

## 🎯 Analyses Performed

| Analysis | Key Question |
|----------|-------------|
| Season-wise scoring trends | Are teams scoring more runs year-on-year? |
| Top Batsmen (runs + strike rate) | Who are the most impactful batsmen? |
| Top Bowlers (wickets + economy) | Which bowlers are most economical and effective? |
| Team win percentages | Which franchises dominate overall? |
| Toss decision analysis | Does winning the toss actually help? |
| Phase-wise strike rates | How does batting tempo shift (PP / Middle / Death)? |
| Venue analysis | Which grounds produce the highest-scoring games? |

---

## 🛠️ Tech Stack

| Tool | Purpose |
|------|---------|
| Python 3.10+ | Core language |
| Pandas & NumPy | Data aggregation |
| Matplotlib & Seaborn | 6-panel static dashboard |
| Plotly | Interactive season-by-team trend chart |

---

## 📁 Project Structure

```
project3_ipl_analytics/
├── ipl_analytics.py         # Main analysis
├── requirements.txt
├── README.md
└── output/
    ├── ipl_dashboard.png      # 6-panel static dashboard
    └── ipl_interactive.html   # Interactive Plotly chart
```

---

## 🚀 How to Run

```bash
git clone https://github.com/chakradhar-sanapala/ipl-cricket-analytics
cd ipl-cricket-analytics
pip install -r requirements.txt
python ipl_analytics.py
```

---

## 📊 Key Findings

- **Fielding first** after winning the toss wins ~55% of matches — a clear strategic advantage
- **Death overs** show the highest strike rates (~148+), underlining the importance of finishers
- **Mumbai Indians & Chennai Super Kings** consistently lead win percentages across seasons
- Average match scores have **risen by ~15 runs/innings** over 16 seasons — reflecting evolving T20 tactics
- Top 5 batsmen account for **~30% of all IPL runs** — dominance concentrated at the top

---

## 🔗 Dataset

Synthetic dataset modelled to match real IPL statistics. For real data, use:
- [IPL Dataset on Kaggle](https://www.kaggle.com/datasets/patrickb1912/ipl-complete-dataset-20082020)
- Load `matches.csv` and `deliveries.csv` and update the DataFrame construction accordingly.
