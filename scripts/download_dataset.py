"""Download official open-data IPL ball-by-ball dataset from Cricsheet (ODbL)."""

from __future__ import annotations

import io
import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
TARGET_CSV = RAW_DIR / "ipl_all_matches.csv"
METADATA_FILE = RAW_DIR / "dataset_metadata.json"

CRICSHEET_URL = "https://cricsheet.org/downloads/ipl_csv2.zip"


def download_cricsheet_ipl(force: bool = False) -> Path:
    """Download and extract all_matches.csv from Cricsheet IPL CSV2 archive."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if TARGET_CSV.exists() and not force:
        print(f"[OK] Dataset already exists at {TARGET_CSV}")
        return TARGET_CSV

    print(f"[INFO] Downloading Cricsheet IPL dataset from {CRICSHEET_URL} ...")
    req = Request(CRICSHEET_URL, headers={"User-Agent": "CricIntel-Dataset-Fetcher/2.0"})
    with urlopen(req, timeout=60) as resp:
        zip_bytes = resp.read()

    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        csv_names = [n for n in zf.namelist() if n.endswith("all_matches.csv")]
        if not csv_names:
            raise ValueError(f"all_matches.csv not found in archive: {zf.namelist()[:10]}")
        TARGET_CSV.write_bytes(zf.read(csv_names[0]))

    df = pd.read_csv(TARGET_CSV, low_memory=False)
    meta = {
        "dataset_name": "Cricsheet IPL Ball-by-Ball (CSV2)",
        "dataset_type": "real_open_data",
        "source_url": CRICSHEET_URL,
        "license": "Open Data Commons Attribution / ODbL (Cricsheet.org)",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "ball_rows": int(len(df)),
        "unique_matches": int(df["match_id"].nunique()) if "match_id" in df.columns else 0,
        "seasons": sorted(df["season"].astype(str).unique().tolist()) if "season" in df.columns else [],
    }
    METADATA_FILE.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[OK] Saved {len(df):,} ball-by-ball rows ({meta['unique_matches']} matches) to {TARGET_CSV}")
    return TARGET_CSV


if __name__ == "__main__":
    download_cricsheet_ipl(force="--force" in sys.argv)
