"""Immediate annuity: governed pricing tools and guardrails.

Annual income = (purchase price / ₹1 lakh) x approved rate for age, sex and option.
"""

from config import (ANNUITY_MAX_AGE, ANNUITY_MAX_PP, ANNUITY_MIN_AGE, ANNUITY_MIN_PP,
                    ANNUITY_OPTIONS, ANNUITY_RATES, SEXES)
from tools.formatting import inr, inr_short
from tools.term_pricing import _sex


def _option(option: str) -> str:
    o = str(option).strip().lower().replace(" ", "_").replace("-", "_")
    aliases = {"life_annuity": "life", "rop": "life_rop", "return_of_purchase_price": "life_rop",
               "life_with_rop": "life_rop", "10_years_certain": "life_10_certain",
               "life_certain": "life_10_certain"}
    o = aliases.get(o, o)
    if o not in ANNUITY_OPTIONS:
        raise ValueError(f"Annuity option '{option}' is not offered. Options: "
                         f"{ANNUITY_OPTIONS}. No rate exists for anything else.")
    return o


def get_annuity_rate(age: int, sex: str, option: str) -> dict:
    """Looks up the approved annual income per ₹1 lakh of purchase price for an age (40-85),
    sex and option (life, life_rop, life_10_certain). The rate is income paid once a year in
    arrears, for life; it is NOT an interest rate or a yield. Raises an error if there is no
    approved row."""
    if not ANNUITY_MIN_AGE <= int(age) <= ANNUITY_MAX_AGE:
        raise ValueError(f"Annuitant age {age} is outside {ANNUITY_MIN_AGE}-{ANNUITY_MAX_AGE}; "
                         f"no approved rate.")
    key = (int(age), _sex(sex), _option(option))
    return {"age": key[0], "sex": SEXES[key[1]], "option": key[2],
            "option_description": ANNUITY_OPTIONS[key[2]],
            "annual_income_per_lakh": ANNUITY_RATES[key],
            "source": "data/annuity_rates.csv (approved table)"}


def calculate_annuity(age: int, sex: str, option: str, purchase_price: int) -> dict:
    """Annual annuity income for a purchase price: (purchase price / ₹1 lakh) x the approved
    rate, rounded to the rupee. Purchase price ₹1 lakh to ₹5 crore; above that, refer. Use this
    for every quote; never multiply yourself."""
    pp = int(purchase_price)
    if not ANNUITY_MIN_PP <= pp <= ANNUITY_MAX_PP:
        raise ValueError(f"Purchase price {inr_short(pp)} is outside {inr_short(ANNUITY_MIN_PP)} "
                         f"to {inr_short(ANNUITY_MAX_PP)}; refer to the annuity desk.")
    r = get_annuity_rate(age, sex, option)
    lakhs = pp / 100000
    income = int(lakhs * r["annual_income_per_lakh"] + 0.5)
    return {"case": f"{r['sex']}, {r['age']}, {r['option_description']}, purchase price {inr_short(pp)}",
            "lakhs_of_purchase_price": lakhs, "rate_per_lakh": r["annual_income_per_lakh"],
            "annual_income": income, "annual_income_inr": inr(income),
            "formula": f"{lakhs:g} x {r['annual_income_per_lakh']:,} = {inr(income)} a year",
            "guaranteed": "The income is fixed at purchase and paid for life (for at least 10 "
                          "years under life_10_certain)."}


def compare_annuity_options(age: int, sex: str, purchase_price: int) -> dict:
    """Annual income for every option at one age and purchase price, side by side, so the
    trade-off (more income vs money back on death vs a guaranteed period) can be explained."""
    return {o: calculate_annuity(age, sex, o, purchase_price)["annual_income_inr"]
            for o in ANNUITY_OPTIONS}
