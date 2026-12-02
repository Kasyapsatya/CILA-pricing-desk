"""Writes the batch files for the demo. Run:  python scenarios/make_scenarios.py

term_quotes_10.csv        10 hand-picked quotes (7 price, 3 are referred by the guardrails)
term_proposals_31mar.csv  the 31 March year-end issuance queue: 10,000 proposals from three
                          bank partners, each with the premium the bank quoted. Seeded, so it is
                          the same file every time. About 3% fall outside the approved basis, and
                          a few quoted premiums were keyed wrongly (standard class quoted for a
                          preferred life, or the high sum assured rebate left off).
"""

import csv
import os
import random
import sys
from pathlib import Path

os.environ.setdefault("GOOGLE_API_KEY", "not-needed-for-data-generation")
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parent))

from tools.term_pricing import calculate_term_premium  # noqa: E402

COLS = ["quote_id", "age", "sex", "smoker", "sum_assured", "term", "uw_class"]

TEN = [
    ["ABC-TL-204715", 38, "M", "NS", 15000000, 30, "preferred"],   # the demo case: ₹19,003
    ["ABC-TL-204716", 38, "M", "NS", 15000000, 30, "standard"],    # the other 38-year-old
    ["ABC-TL-204717", 29, "F", "NS", 10000000, 35, "preferred"],
    ["ABC-TL-204718", 45, "M", "S", 5000000, 20, "standard"],
    ["ABC-TL-204719", 58, "M", "NS", 10000000, 30, "standard"],    # maturity 88 > 85: referred
    ["ABC-TL-204720", 34, "M", "occasional", 7500000, 25, "standard"],  # smoker status: referred
    ["ABC-TL-204721", 41, "F", "NS", 20000000, 25, "preferred"],
    ["ABC-TL-204722", 50, "M", "NS", 5000000, 25, "standard"],
    ["ABC-TL-204723", 36, "M", "NS", 25000000, 30, "preferred"],
    ["ABC-TL-204724", 44, "M", "NS", 7500000, 20, "rated"],         # rated life: referred
]

BANKS = ["Partner Bank A", "Partner Bank B", "Partner Bank C"]
SA_CHOICES = [2500000, 5000000, 7500000, 10000000, 15000000, 20000000, 30000000, 50000000]


def quoted(row, slip):
    """The premium the bank quoted. Normally the correct premium; 'slip' injects a keying error."""
    _, age, sex, smoker, sa, term, cls = row
    if slip == "standard_for_preferred":
        return calculate_term_premium(age, sex, smoker, sa, term, "standard")["final_annual_premium"]
    q = calculate_term_premium(age, sex, smoker, sa, term, cls)
    if slip == "rebate_left_off":
        return int(q["final_annual_premium"] / q["high_sa_rebate"] + 0.5)
    return q["final_annual_premium"]


def queue_31mar(n=10000, seed=31032027):
    rng = random.Random(seed)
    rows = [[*TEN[0], BANKS[0], 19003], [*TEN[1], BANKS[0], 22356]]
    for k in range(2, n):
        age = rng.randint(21, 60)
        term = rng.choice([t for t in (10, 15, 20, 25, 30, 35, 40) if age + t <= 85])
        row = [f"ABC-TL-{204715 + k}", age, rng.choice("MMMF"), rng.choice(["NS"] * 5 + ["S"]),
               rng.choice(SA_CHOICES), term, rng.choice(["preferred", "standard", "standard"])]
        r = rng.random()
        slip = None
        if r < 0.008:
            row[5] = rng.choice([35, 40]) if age > 50 else row[5]   # may break maturity 85
        elif r < 0.016:
            row[3] = rng.choice(["occasional", "quit last year", "tobacco chewing"])
        elif r < 0.024:
            row[6] = rng.choice(["rated", "sub-standard"])
        elif r < 0.030:
            row[4] = rng.choice([120000000, 150000000])              # above ₹10 crore
        elif r < 0.036 and row[6] == "preferred":
            slip = "standard_for_preferred"
        elif r < 0.040 and row[4] >= 5000000:
            slip = "rebate_left_off"
        try:
            q = quoted(row, slip)
        except ValueError:
            q = ""                                                    # bank could not quote it either
        rows.append([*row, rng.choice(BANKS), q])
    return rows


if __name__ == "__main__":
    with (OUT / "term_quotes_10.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        w.writerows(TEN)
    with (OUT / "term_proposals_31mar.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLS + ["bank_partner", "quoted_premium"])
        w.writerows(queue_31mar())
    print("wrote term_quotes_10.csv and term_proposals_31mar.csv")
