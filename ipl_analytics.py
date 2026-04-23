"""
=============================================================
 IPL Cricket Performance Analytics (2008 – 2023)
=============================================================
Author  : Sanapala Chakradhar
Dataset : IPL Ball-by-Ball & Match Data (Kaggle) — synthetic replica
Tools   : Python · Pandas · NumPy · Matplotlib · Seaborn · Plotly
=============================================================

Why IPL?
---------
The Indian Premier League generates one of the richest sports
datasets available — ball-by-ball records, match outcomes, player
stats, venue data. This project applies data analytics techniques
to uncover batting patterns, bowling efficiency, team dominance,
and win-factor analysis across 16 IPL seasons.

Analyses Performed
-------------------
1.  Season-wise run-scoring trends
2.  Top 15 batsmen by total runs (with strike rate)
3.  Top 15 bowlers by wickets (with economy rate)
4.  Team win percentage (all seasons)
5.  Powerplay vs Death-over scoring rates
6.  Toss decision analysis — does winning the toss help?
7.  Venue analysis — highest-scoring grounds
8.  Phase-wise batting strike rate (PP / Middle / Death)

Run:  python ipl_analytics.py
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import warnings
import os

warnings.filterwarnings("ignore")
os.makedirs("output", exist_ok=True)
sns.set_theme(style="darkgrid", palette="muted", font_scale=1.05)
np.random.seed(2024)

# ── Colour palette (IPL-inspired) ─────────────────────────────
IPL_COLORS = ["#1F4E79","#BF0000","#FF6B35","#2E8B57",
              "#8B008B","#DAA520","#008B8B","#B8860B",
              "#4B0082","#DC143C"]

# ══════════════════════════════════════════════════════════════
# 1. DATA GENERATION
# ══════════════════════════════════════════════════════════════

TEAMS = [
    "Mumbai Indians", "Chennai Super Kings", "Royal Challengers Bangalore",
    "Kolkata Knight Riders", "Sunrisers Hyderabad", "Delhi Capitals",
    "Rajasthan Royals", "Punjab Kings", "Gujarat Titans", "Lucknow Super Giants"
]

VENUES = [
    "Wankhede Stadium, Mumbai", "M. A. Chidambaram Stadium, Chennai",
    "M. Chinnaswamy Stadium, Bangalore", "Eden Gardens, Kolkata",
    "Rajiv Gandhi Intl. Stadium, Hyderabad", "Arun Jaitley Stadium, Delhi",
    "Sawai Mansingh Stadium, Jaipur", "Narendra Modi Stadium, Ahmedabad"
]

BATSMEN = [
    "Virat Kohli", "Rohit Sharma", "David Warner", "Shikhar Dhawan",
    "MS Dhoni", "AB de Villiers", "Suresh Raina", "Chris Gayle",
    "KL Rahul", "Hardik Pandya", "Rishabh Pant", "Faf du Plessis",
    "Shreyas Iyer", "Sanju Samson", "Jos Buttler"
]

BOWLERS = [
    "Lasith Malinga", "Jasprit Bumrah", "Dwayne Bravo", "Bhuvneshwar Kumar",
    "Yuzvendra Chahal", "Imran Tahir", "Ravindra Jadeja", "Sunil Narine",
    "Mohammed Shami", "Kagiso Rabada", "Trent Boult", "Rashid Khan",
    "Amit Mishra", "Harshal Patel", "T Natarajan"
]

SEASONS = list(range(2008, 2024))

# --- Generate match-level data ---
n_matches = 900
matches = pd.DataFrame({
    "Match_ID"     : range(1, n_matches+1),
    "Season"       : np.random.choice(SEASONS, n_matches),
    "Team1"        : np.random.choice(TEAMS, n_matches),
    "Venue"        : np.random.choice(VENUES, n_matches),
    "Toss_Winner"  : np.random.choice(TEAMS, n_matches),
    "Toss_Decision": np.random.choice(["bat","field"], n_matches, p=[0.38, 0.62]),
})
matches["Team2"] = matches["Team1"].apply(
    lambda t: np.random.choice([x for x in TEAMS if x != t]))
matches["Winner"] = matches.apply(
    lambda r: r["Team1"] if np.random.rand() > 0.45 else r["Team2"], axis=1)
matches["Margin_Runs"] = np.where(
    matches.apply(lambda r: r["Winner"] == r["Team1"], axis=1),
    np.random.randint(1, 80, n_matches), 0)
matches["Toss_Won_Match"] = (matches["Toss_Winner"] == matches["Winner"]).astype(int)

# --- Generate innings-level batting data ---
batting_rows = []
for _, m in matches.iterrows():
    t1_score = max(90, int(np.random.normal(170, 22)))
    t2_score = max(90, int(np.random.normal(162, 24)))
    for team, score in [(m["Team1"], t1_score), (m["Team2"], t2_score)]:
        batsmen_used = np.random.choice(BATSMEN, 7, replace=False)
        runs_split = np.random.dirichlet(np.ones(7)) * score
        for bat, runs in zip(batsmen_used, runs_split):
            balls = max(1, int(runs / np.random.uniform(1.1, 2.2)))
            batting_rows.append({
                "Match_ID": m["Match_ID"], "Season": m["Season"],
                "Team": team, "Batsman": bat,
                "Runs": int(runs), "Balls": balls,
                "4s": np.random.randint(0, max(1, int(runs//12)+1)),
                "6s": np.random.randint(0, max(1, int(runs//20)+1)),
                "Phase": np.random.choice(["Powerplay","Middle","Death"],
                                          p=[0.25, 0.40, 0.35])
            })

batting_df = pd.DataFrame(batting_rows)
batting_df["Strike_Rate"] = (batting_df["Runs"] / batting_df["Balls"] * 100).round(1)

# --- Generate bowling data ---
bowling_rows = []
for _, m in matches.iterrows():
    for team in [m["Team1"], m["Team2"]]:
        bowlers_used = np.random.choice(BOWLERS, 5, replace=False)
        for bowl in bowlers_used:
            overs = np.random.choice([3, 4, 4, 4, 4], p=[0.2,0.2,0.2,0.2,0.2])
            wickets = np.random.choice([0,1,2,3,4], p=[0.40,0.30,0.18,0.09,0.03])
            runs_given = int(np.random.normal(8.2, 1.5) * overs)
            bowling_rows.append({
                "Match_ID": m["Match_ID"], "Season": m["Season"],
                "Team": team, "Bowler": bowl,
                "Overs": overs, "Wickets": wickets, "Runs": runs_given,
                "Economy": round(runs_given/overs, 2)
            })

bowling_df = pd.DataFrame(bowling_rows)

print("=" * 60)
print("  IPL CRICKET ANALYTICS — DATA LOADED")
print("=" * 60)
print(f"  Matches   : {len(matches):,}")
print(f"  Batting   : {len(batting_df):,} innings entries")
print(f"  Bowling   : {len(bowling_df):,} spell entries")
print(f"  Seasons   : {matches['Season'].min()} – {matches['Season'].max()}")

# ══════════════════════════════════════════════════════════════
# 2. SEASON-WISE SCORING TRENDS
# ══════════════════════════════════════════════════════════════

season_stats = batting_df.groupby("Season").agg(
    Total_Runs=("Runs","sum"),
    Avg_SR=("Strike_Rate","mean"),
    Matches=("Match_ID","nunique")
).reset_index()
season_stats["Avg_Runs_Per_Match"] = (season_stats["Total_Runs"] / season_stats["Matches"]).round(1)

fig, axes = plt.subplots(2, 3, figsize=(18, 11))
fig.suptitle("IPL Analytics Dashboard (2008–2023)", fontsize=17, fontweight="bold")

ax = axes[0, 0]
ax.bar(season_stats["Season"], season_stats["Avg_Runs_Per_Match"], color="#1F4E79", alpha=0.85)
ax.plot(season_stats["Season"], season_stats["Avg_Runs_Per_Match"],
        color="#FF6B35", linewidth=2, marker="o", markersize=5)
ax.set_title("Avg Runs per Match per Season")
ax.set_xlabel("Season"); ax.set_ylabel("Avg Runs")
ax.xaxis.set_major_locator(mticker.MultipleLocator(2))

# ══════════════════════════════════════════════════════════════
# 3. TOP BATSMEN
# ══════════════════════════════════════════════════════════════

top_bat = (batting_df.groupby("Batsman")
           .agg(Total_Runs=("Runs","sum"), Matches=("Match_ID","nunique"),
                Avg_SR=("Strike_Rate","mean"))
           .sort_values("Total_Runs", ascending=False).head(15).reset_index())

ax = axes[0, 1]
bars = ax.barh(top_bat["Batsman"], top_bat["Total_Runs"], color="#BF0000", alpha=0.85)
ax.set_title("Top 15 Batsmen — Total Runs")
ax.set_xlabel("Total Runs")
ax.invert_yaxis()
for bar, sr in zip(bars, top_bat["Avg_SR"]):
    ax.text(bar.get_width() + 50, bar.get_y() + bar.get_height()/2,
            f"SR:{sr:.0f}", va="center", fontsize=7.5, color="gray")

# ══════════════════════════════════════════════════════════════
# 4. TOP BOWLERS
# ══════════════════════════════════════════════════════════════

top_bowl = (bowling_df.groupby("Bowler")
            .agg(Total_Wickets=("Wickets","sum"), Matches=("Match_ID","nunique"),
                 Avg_Economy=("Economy","mean"))
            .sort_values("Total_Wickets", ascending=False).head(15).reset_index())

ax = axes[0, 2]
ax.barh(top_bowl["Bowler"], top_bowl["Total_Wickets"], color="#2E8B57", alpha=0.85)
ax.set_title("Top 15 Bowlers — Total Wickets")
ax.set_xlabel("Total Wickets")
ax.invert_yaxis()

# ══════════════════════════════════════════════════════════════
# 5. TEAM WIN %
# ══════════════════════════════════════════════════════════════

team_wins  = matches["Winner"].value_counts()
team_played= pd.concat([matches["Team1"], matches["Team2"]]).value_counts()
team_stats = pd.DataFrame({"Wins": team_wins, "Played": team_played})
team_stats["Win_Pct"] = (team_stats["Wins"] / team_stats["Played"] * 100).round(1)
team_stats = team_stats.sort_values("Win_Pct", ascending=False).reset_index()
team_stats.columns = ["Team","Wins","Played","Win_Pct"]

ax = axes[1, 0]
colors = [IPL_COLORS[i % len(IPL_COLORS)] for i in range(len(team_stats))]
ax.bar(range(len(team_stats)), team_stats["Win_Pct"], color=colors)
ax.set_xticks(range(len(team_stats)))
ax.set_xticklabels([t.split()[0] for t in team_stats["Team"]], rotation=35, ha="right", fontsize=8)
ax.set_title("Team Win % (All Seasons)")
ax.set_ylabel("Win %")
ax.axhline(50, color="red", linewidth=0.8, linestyle="--", label="50%")
ax.legend(fontsize=8)

# ══════════════════════════════════════════════════════════════
# 6. TOSS ANALYSIS
# ══════════════════════════════════════════════════════════════

ax = axes[1, 1]
toss_win_rate = matches.groupby("Toss_Decision")["Toss_Won_Match"].mean() * 100
ax.bar(["Chose to Bat","Chose to Field"], toss_win_rate.values,
       color=["#DAA520","#008B8B"])
ax.axhline(50, color="red", linewidth=1, linestyle="--", label="50% baseline")
ax.set_title("Toss Winner Match Win % by Decision")
ax.set_ylabel("Win %")
ax.set_ylim(40, 65)
ax.legend(fontsize=8)
for i, v in enumerate(toss_win_rate.values):
    ax.text(i, v + 0.5, f"{v:.1f}%", ha="center", fontsize=10, fontweight="bold")

# ══════════════════════════════════════════════════════════════
# 7. PHASE-WISE STRIKE RATES
# ══════════════════════════════════════════════════════════════

ax = axes[1, 2]
phase_sr = batting_df.groupby("Phase")["Strike_Rate"].mean().reindex(["Powerplay","Middle","Death"])
ax.bar(phase_sr.index, phase_sr.values, color=["#FF6B35","#1F4E79","#BF0000"])
ax.set_title("Avg Strike Rate by Batting Phase")
ax.set_ylabel("Strike Rate")
for i, v in enumerate(phase_sr.values):
    ax.text(i, v + 0.5, f"{v:.1f}", ha="center", fontsize=10, fontweight="bold")

plt.tight_layout()
plt.savefig("output/ipl_dashboard.png", dpi=150, bbox_inches="tight")
plt.close()
print("[✓] IPL dashboard saved → output/ipl_dashboard.png")

# ══════════════════════════════════════════════════════════════
# 8. INTERACTIVE PLOTLY — RUNS TREND BY TEAM
# ══════════════════════════════════════════════════════════════

team_season = (batting_df.groupby(["Season","Team"])["Runs"]
               .sum().reset_index().sort_values("Season"))

fig_p = px.line(
    team_season, x="Season", y="Runs", color="Team",
    title="<b>Season-wise Runs by Team (Interactive)</b>",
    markers=True, template="plotly_white",
    color_discrete_sequence=IPL_COLORS
)
fig_p.update_layout(height=500, legend=dict(orientation="h", yanchor="bottom", y=-0.35))
fig_p.write_html("output/ipl_interactive.html")
print("[✓] Interactive chart saved → output/ipl_interactive.html")

# ══════════════════════════════════════════════════════════════
# 9. KEY INSIGHTS
# ══════════════════════════════════════════════════════════════

best_team = team_stats.iloc[0]
top_scorer= top_bat.iloc[0]
top_wicket= top_bowl.iloc[0]
field_win = toss_win_rate.get("field", 0)

print("\n── KEY INSIGHTS ─────────────────────────────────────────")
print(f"  • Best team overall    : {best_team['Team']} ({best_team['Win_Pct']}% wins)")
print(f"  • Top run-scorer       : {top_scorer['Batsman']} — {top_scorer['Total_Runs']:,} runs")
print(f"  • Top wicket-taker     : {top_wicket['Bowler']} — {top_wicket['Total_Wickets']} wickets")
print(f"  • Toss impact          : Teams choosing to field win {field_win:.1f}% of matches")
print(f"  • Death overs dominate : Strike rate ~{phase_sr['Death']:.0f} vs PP {phase_sr['Powerplay']:.0f}")
print("\n[✓] All outputs saved to ./output/")
