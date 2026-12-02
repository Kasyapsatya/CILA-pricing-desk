"""Builds the approved rate tables the pricing tools read (data/*.csv).

ABC Life is hypothetical; so is this basis. The tables are generated once from a simple
mortality basis, then frozen as CSV files: the tools only ever read the CSVs, the way a
production tool reads an approved rate table. Run:  python data/make_tables.py

Term: level annual premium per ₹1,000 sum assured, by age, sex, smoker status and term,
      scaled so that the reference cell (male 38, non-smoker, 30 years) is exactly 1.62.
Annuity: annual income per ₹1 lakh purchase price, by age, sex and option.
"""

import csv
from pathlib import Path

OUT = Path(__file__).resolve().parent

# --- Mortality basis (Gompertz-Makeham), illustrative -----------------------------------
A, B, C = 0.0004, 0.000035, 1.1


def q(age, sex, smoker=False, light=1.0):
    mu = A + B * C ** age
    mult = (0.75 if sex == "F" else 1.0) * (1.9 if smoker else 1.0) * light
    return min(1.0, mu * mult)


def term_raw(age, sex, smoker, n, i=0.065, load=0.35):
    """Net level premium per 1,000 SA for an n-year term assurance, with a flat loading."""
    v = 1 / (1 + i)
    surv, a_due, assur = 1.0, 0.0, 0.0
    for t in range(n):
        qx = q(age + t, sex, smoker)
        a_due += surv * v ** t
        assur += surv * qx * v ** (t + 1)
        surv *= 1 - qx
    return 1000 * assur / a_due * (1 + load)


TERMS = [10, 15, 20, 25, 30, 35, 40]
AGES = range(18, 66)
MAX_MATURITY_AGE = 85
SCALE = 1.62 / term_raw(38, "M", False, 30)


def annuity_factors(age, sex, i=0.06):
    """Annuity-immediate (annual, in arrears) and whole-life assurance for annuitants."""
    v = 1 / (1 + i)
    surv, a_imm, assur, t = 1.0, 0.0, 0.0, 0
    while surv > 1e-6 and age + t < 120:
        qx = q(age + t, sex, light=0.7)
        assur += surv * qx * v ** (t + 1)
        surv *= 1 - qx
        a_imm += surv * v ** (t + 1)
        t += 1
    return a_imm, assur


def certain_then_life(age, sex, n=10, i=0.06):
    v = 1 / (1 + i)
    certain = sum(v ** k for k in range(1, n + 1))
    surv = 1.0
    for t in range(n):
        surv *= 1 - q(age + t, sex, light=0.7)
    a_later, _ = annuity_factors(age + n, sex, i)
    return certain + surv * v ** n * a_later


if __name__ == "__main__":
    rows = []
    for age in AGES:
        for sex in ("M", "F"):
            for smoker in ("NS", "S"):
                for n in TERMS:
                    if age + n <= MAX_MATURITY_AGE:
                        rate = round(term_raw(age, sex, smoker == "S", n) * SCALE, 2)
                        rows.append([age, sex, smoker, n, rate])
    with (OUT / "term_rates.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["age", "sex", "smoker", "term", "rate_per_1000_sa"])
        w.writerows(rows)

    arows = []
    for age in range(40, 86):
        for sex in ("M", "F"):
            a_imm, assur = annuity_factors(age, sex)
            expense = 0.98
            life = 100000 * expense / a_imm
            rop = 100000 * expense * (1 - assur) / a_imm
            cert = 100000 * expense / certain_then_life(age, sex)
            for option, r in (("life", life), ("life_rop", rop), ("life_10_certain", cert)):
                arows.append([age, sex, option, round(r)])
    with (OUT / "annuity_rates.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["age", "sex", "option", "annual_income_per_lakh"])
        w.writerows(arows)
    print(f"term rows {len(rows)}, annuity rows {len(arows)}")
