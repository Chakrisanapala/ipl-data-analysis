# CricIntel — Interview Preparation Guide

## 1. 30-Second Pitch
> "I built **CricIntel**, a historical IPL ball-by-ball analytics and strategy platform powered by official Cricsheet open data, DuckDB SQL, SciPy hypothesis tests, and a time-aware Chase Win ML predictor."

## 2. Differentiation from Auction Scouting
- Unlike `royal-edge-cricket-intelligence` (which focuses on IPL 2027 auction valuation and BPRI/BOWPRI pressure rankings), **CricIntel** focuses on historical match evolution, Powerplay/Middle/Death phase tempo, venue chase bias, batter-vs-bowler matchups, and DuckDB OLAP SQL queries.

## 3. Technical Highlights
- **Time-Aware ML:** Splits chronologically by `season` (never random split) and computes `venue_avg_1st_inn` strictly on training seasons to prevent target leakage.
- **Statistical Rigor:** Exact Binomial Test on chasing vs. defending win proportions and Kruskal-Wallis H-test across match phases.
