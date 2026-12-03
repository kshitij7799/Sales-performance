"""Central place for file paths and project-wide constants."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# ---- inputs -----------------------------------------------------------------
DATA_RAW = ROOT / "data" / "raw" / "dataset.csv"
ANOMALY_LOG = ROOT / "data" / "raw" / "anomaly_log.csv"  # ground truth for generated rows only
ORIGINAL_ROWS = 500  # rows 1..500 came with the brief; rows 501+ were AI-generated

# ---- processed data ---------------------------------------------------------
DATA_PROCESSED = ROOT / "data" / "processed" / "sales_clean.csv"
REP_ALIAS_MAP = ROOT / "data" / "private" / "rep_alias_map.csv"  # keep private
DICTIONARY = ROOT / "data" / "data_dictionary.csv"

# ---- outputs ----------------------------------------------------------------
OUT = ROOT / "outputs"
FIG = OUT / "figures"
TABLES = OUT / "tables"
DB = OUT / "sales.db"
EXCEL = OUT / "Sales_Performance_Workbook.xlsx"
KPI_JSON = OUT / "kpi_summary.json"
CLEAN_REPORT = OUT / "cleaning_report.json"
SQL_FILE = ROOT / "sql" / "queries.sql"

# ---- business rules ---------------------------------------------------------
TARGET_MISS_THRESHOLD = 75.0   # achievement % below this is flagged as a target-miss anomaly
NEAR_ZERO_UNITS = 2            # a line with <= this many units is flagged
SPIKE_SIGMA = 3.0              # robust z-score (MAD based) above which units are a spike
Q4_MONTHS = (10, 11, 12)


def ensure_dirs() -> None:
    for p in (FIG, TABLES, DATA_PROCESSED.parent, REP_ALIAS_MAP.parent):
        p.mkdir(parents=True, exist_ok=True)
