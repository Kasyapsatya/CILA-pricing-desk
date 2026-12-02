"""Shared configuration: API key, model, session storage, and the approved pricing basis.

Every factor and limit the tools apply lives here or in the frozen CSV rate tables in
data/. Nothing numeric lives in a prompt.
"""

import csv
import os
from pathlib import Path

from agno.db.sqlite import SqliteDb
from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "data"

load_dotenv(APP_DIR / ".env")
if not os.environ.get("GOOGLE_API_KEY"):
    raise SystemExit(
        "GOOGLE_API_KEY is not set. Copy .env.example to .env and add your Gemini API key."
    )

MODEL_ID = os.environ.get("MODEL_ID", "gemini-3.5-flash-lite")  # same model as the health desk
db = SqliteDb(db_file=str(APP_DIR / "agentos.db"))


def _read(name):
    with (DATA_DIR / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


# --- Term: approved rate table (data/term_rates.csv, built by data/make_tables.py) ---------
# key: (age, sex, smoker, term) -> level annual premium per ₹1,000 sum assured
TERM_RATES = {(int(r["age"]), r["sex"], r["smoker"], int(r["term"])): float(r["rate_per_1000_sa"])
              for r in _read("term_rates.csv")}

TERM_MIN_ENTRY_AGE, TERM_MAX_ENTRY_AGE, TERM_MAX_MATURITY_AGE = 18, 65, 85
TERM_OPTIONS = [10, 15, 20, 25, 30, 35, 40]
SEXES = {"M": "male", "F": "female"}
SMOKER_STATUSES = {"NS": "non-smoker", "S": "smoker"}

# Underwriting class factors. Any other class (rated, sub-standard, postponed) is not priced
# here: it goes to the underwriter.
UW_CLASS_FACTORS = {"preferred": 0.85, "standard": 1.00}

# High sum assured rebate bands: (from, up to but excluding, factor)
SA_BANDS = [(2_500_000, 5_000_000, 1.00), (5_000_000, 10_000_000, 0.96),
            (10_000_000, 20_000_000, 0.92), (20_000_000, 100_000_001, 0.88)]
TERM_MIN_SA, TERM_MAX_SA = 2_500_000, 100_000_000   # ₹25 lakh to ₹10 crore

GST_NOTE = "No GST: individual life insurance premiums have been exempt since 22 September 2025."

# --- Annuity: approved rate table (data/annuity_rates.csv) ---------------------------------
# key: (age, sex, option) -> annual income per ₹1 lakh of purchase price
ANNUITY_RATES = {(int(r["age"]), r["sex"], r["option"]): int(r["annual_income_per_lakh"])
                 for r in _read("annuity_rates.csv")}
ANNUITY_OPTIONS = {
    "life": "Life annuity: income for life, nothing paid on death",
    "life_rop": "Life annuity with return of purchase price on death",
    "life_10_certain": "Life annuity, guaranteed for at least 10 years",
}
ANNUITY_MIN_AGE, ANNUITY_MAX_AGE = 40, 85
ANNUITY_MIN_PP, ANNUITY_MAX_PP = 100_000, 50_000_000  # ₹1 lakh to ₹5 crore
