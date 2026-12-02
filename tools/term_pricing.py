"""Term life: governed pricing tools and guardrails.

Premium = (sum assured / 1,000) x base rate x underwriting-class factor x high-SA rebate.
Every factor comes from config.py or the frozen rate table; a case outside the approved
basis raises an error with the reason, so the agent can only refer it, never estimate it.
"""

from config import (GST_NOTE, SA_BANDS, SEXES, SMOKER_STATUSES, TERM_MAX_ENTRY_AGE,
                    TERM_MAX_MATURITY_AGE, TERM_MAX_SA, TERM_MIN_ENTRY_AGE, TERM_MIN_SA,
                    TERM_OPTIONS, TERM_RATES, UW_CLASS_FACTORS)
from tools.formatting import inr, inr_short


# --- Normalisation: only unambiguous spellings are accepted ---------------------------------
def _sex(sex: str) -> str:
    s = str(sex).strip().lower()
    if s in ("m", "male"):
        return "M"
    if s in ("f", "female"):
        return "F"
    raise ValueError(f"Sex '{sex}' is not in the rate table (male or female only).")


def _smoker(smoker: str) -> str:
    s = str(smoker).strip().lower().replace("-", " ").replace("_", " ")
    if s in ("ns", "non smoker", "nonsmoker", "no", "never"):
        return "NS"
    if s in ("s", "smoker", "yes"):
        return "S"
    raise ValueError(f"Smoker status '{smoker}' is not a rated category. The rate table has "
                     f"{list(SMOKER_STATUSES.values())} only; anything else (occasional, "
                     f"quit recently, tobacco chewing) is decided by an underwriter.")


# --- Guardrails ----------------------------------------------------------------------------
def check_term_eligibility(age: int, term: int) -> dict:
    """GUARDRAIL: entry age 18-65, maturity age (age + term) at most 85, and a policy term from
    the approved list. Returns ok=False with every reason that fails."""
    reasons = []
    if not TERM_MIN_ENTRY_AGE <= int(age) <= TERM_MAX_ENTRY_AGE:
        reasons.append(f"entry age {age} is outside {TERM_MIN_ENTRY_AGE}-{TERM_MAX_ENTRY_AGE}")
    if int(age) + int(term) > TERM_MAX_MATURITY_AGE:
        reasons.append(f"maturity age {int(age) + int(term)} is above the limit of "
                       f"{TERM_MAX_MATURITY_AGE}")
    if int(term) not in TERM_OPTIONS:
        reasons.append(f"a {term}-year term is not offered; terms are {TERM_OPTIONS}")
    return {"ok": not reasons, "reasons": reasons}


# --- Tools ---------------------------------------------------------------------------------
def get_term_rate(age: int, sex: str, smoker: str, term: int) -> dict:
    """Tool 1 - base rate. Looks up the approved level annual premium per ₹1,000 sum assured
    for an age, sex, smoker status and policy term. This is a PREMIUM RATE payable every year
    for the whole term; it is NOT the probability of dying this year. Raises an error if there
    is no approved row (the case must be referred, never estimated)."""
    elig = check_term_eligibility(age, term)
    if not elig["ok"]:
        raise ValueError("Cannot price: " + "; ".join(elig["reasons"]) + ".")
    key = (int(age), _sex(sex), _smoker(smoker), int(term))
    if key not in TERM_RATES:
        raise ValueError(f"No approved rate-table row for {key}.")
    return {"age": key[0], "sex": SEXES[key[1]], "smoker": SMOKER_STATUSES[key[2]],
            "term": key[3], "rate_per_1000_sa": TERM_RATES[key],
            "meaning": "level annual premium per ₹1,000 of sum assured, paid every year of the term",
            "source": "data/term_rates.csv (approved table)"}


def get_uw_class_factor(uw_class: str) -> dict:
    """Tool 2 - underwriting class factor: preferred 0.85, standard 1.00. Preferred reflects
    better expected mortality from underwriting evidence (health, lifestyle, income, education).
    Rated, sub-standard or any other class is not priced here; it goes to the underwriter."""
    c = str(uw_class).strip().lower()
    if c not in UW_CLASS_FACTORS:
        raise ValueError(f"Underwriting class '{uw_class}' is not priced by this desk; only "
                         f"{list(UW_CLASS_FACTORS)} are. Refer the case to underwriting.")
    return {"uw_class": c, "factor": UW_CLASS_FACTORS[c]}


def get_high_sa_rebate(sum_assured: int) -> dict:
    """Tool 3 - high sum assured rebate. Larger policies carry the fixed per-policy costs over
    more cover, so the rate per ₹1,000 falls by band: ₹25 lakh-₹50 lakh 1.00, ₹50 lakh-₹1 crore
    0.96, ₹1 crore-₹2 crore 0.92, ₹2 crore-₹10 crore 0.88. Outside ₹25 lakh-₹10 crore: refer."""
    sa = int(sum_assured)
    if not TERM_MIN_SA <= sa <= TERM_MAX_SA:
        raise ValueError(f"Sum assured {inr_short(sa)} is outside the approved range "
                         f"{inr_short(TERM_MIN_SA)} to {inr_short(TERM_MAX_SA)}; refer to "
                         f"underwriting (financial underwriting needed above the range).")
    for lo, hi, factor in SA_BANDS:
        if lo <= sa < hi:
            band = f"{inr_short(lo)} to under {inr_short(hi)}" if hi < TERM_MAX_SA else f"{inr_short(lo)} and above"
            return {"sum_assured": inr_short(sa), "band": band, "factor": factor}
    raise ValueError("no band")  # unreachable: bands cover the whole range


def calculate_term_premium(age: int, sex: str, smoker: str, sum_assured: int, term: int,
                           uw_class: str = "standard") -> dict:
    """Combines the three tools into the annual premium, with the full build-up:
    (sum assured / 1,000) x base rate x underwriting-class factor x high-SA rebate, rounded to
    the rupee. Use this for every quote; never multiply the factors yourself."""
    rate = get_term_rate(age, sex, smoker, term)
    uw = get_uw_class_factor(uw_class)
    sa = get_high_sa_rebate(sum_assured)
    units = int(sum_assured) / 1000
    base = units * rate["rate_per_1000_sa"]
    after_uw = base * uw["factor"]
    exact = after_uw * sa["factor"]
    final = int(exact + 0.5)
    diff = _difference_from_base(base, after_uw, final, uw, sa)
    return {
        "case": f"{rate['sex']}, {rate['age']}, {rate['smoker']}, {inr_short(int(sum_assured))}, "
                f"{rate['term']}-year term, {uw['uw_class']} class",
        "units_of_1000": int(units),
        "base_rate_per_1000": rate["rate_per_1000_sa"],
        "base_premium": inr(base),
        "uw_class_factor": uw["factor"],
        "after_uw_class": inr(after_uw),
        "high_sa_band": sa["band"],
        "high_sa_rebate": sa["factor"],
        "exact": round(exact, 1),
        "final_annual_premium": final,
        "final_annual_premium_inr": inr(final),
        "formula": f"{int(units):,} x {rate['rate_per_1000_sa']:.2f} x {uw['factor']:.2f} x {sa['factor']:.2f} "
                   f"= {exact:,.1f} -> {inr(final)} a year",
        "difference_from_base": diff,
        "plain_explanation": diff["sentence"],
        "tax": GST_NOTE,
        "guaranteed": "The premium is level and guaranteed for the full term once issued.",
    }


def _difference_from_base(base, after_uw, final, uw, sa) -> dict:
    """How the final premium differs from the base-rate premium (sum assured / 1,000 x base
    rate), split by factor in the order applied. Steps are measured on rupee-rounded amounts, so
    they always add up exactly to the total difference."""
    base_r, uw_r = int(base + 0.5), int(after_uw + 0.5)
    steps = [
        {"factor": f"{uw['uw_class']} underwriting class (x{uw['factor']:.2f})",
         "label": f"{uw['uw_class']} class", "effect": uw_r - base_r},
        {"factor": f"high sum assured rebate, {sa['band']} band (x{sa['factor']:.2f})",
         "label": f"the high sum assured rebate ({sa['band']})", "effect": final - uw_r},
    ]
    total = final - base_r
    pct_total = total / base_r if base_r else 0.0
    moved = [s for s in steps if s["effect"]]
    if moved:
        parts = [f"{s['label']} {'saves' if s['effect'] < 0 else 'adds'} {inr(abs(s['effect']))}"
                 for s in moved]
        sentence = (f"{inr(final)} a year: {inr(abs(total))} ({abs(pct_total):.1%}) "
                    f"{'below' if total < 0 else 'above'} the base-rate premium of {inr(base_r)}. "
                    f"{'; '.join(parts)[0].upper()}{'; '.join(parts)[1:]}.")
    else:
        sentence = f"{inr(final)} a year: equal to the base-rate premium; no factor moved it."
    return {"base_rate_premium": base_r, "base_rate_premium_inr": inr(base_r),
            "steps": [{**s, "effect_inr": ("-" if s["effect"] < 0 else "+") + inr(abs(s["effect"]))}
                      for s in steps],
            "total_difference": total,
            "total_difference_inr": ("-" if total < 0 else "+") + inr(abs(total)),
            "total_difference_pct": f"{pct_total:+.1%}",
            "sentence": sentence}


def compare_term_rates(age: int, sex: str, term: int) -> dict:
    """Shows the approved base rates around one cell, for 'why' questions: the same age and
    term for non-smoker vs smoker, and the same person on the other approved terms. Rates are
    per ₹1,000 sum assured, per year."""
    s = _sex(sex)
    by_smoker = {SMOKER_STATUSES[k]: TERM_RATES.get((int(age), s, k, int(term))) for k in SMOKER_STATUSES}
    by_term = {t: TERM_RATES[(int(age), s, "NS", t)] for t in TERM_OPTIONS
               if (int(age), s, "NS", t) in TERM_RATES}
    return {"age": int(age), "sex": SEXES[s], "term": int(term),
            "non_smoker_vs_smoker": by_smoker, "non_smoker_rate_by_term": by_term}
