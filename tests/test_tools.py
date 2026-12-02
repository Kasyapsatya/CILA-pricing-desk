"""Checks every demo figure and guardrail. Run from the app folder:
    python tests/test_tools.py
No API key or network needed (a dummy key is set before importing config)."""

import csv
import os
import sys
from pathlib import Path

os.environ.setdefault("GOOGLE_API_KEY", "dummy-for-tests")
APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

from tools.annuity_pricing import calculate_annuity, compare_annuity_options  # noqa: E402
from tools.policy_docs import search_policy_docs  # noqa: E402
from tools.term_pricing import (calculate_term_premium, compare_term_rates,  # noqa: E402
                                get_high_sa_rebate, get_term_rate, get_uw_class_factor)
from tools.year_end import get_queue_result, list_queue_exceptions, run_year_end_queue  # noqa: E402


def refused(fn, *a):
    try:
        fn(*a)
    except ValueError as e:
        return str(e)
    raise AssertionError(f"{fn.__name__}{a} should have been refused")


def main():
    # the demo quote ABC-TL-204715
    q = calculate_term_premium(38, "male", "non-smoker", 15000000, 30, "preferred")
    assert get_term_rate(38, "M", "NS", 30)["rate_per_1000_sa"] == 1.62
    assert get_uw_class_factor("preferred")["factor"] == 0.85
    assert get_high_sa_rebate(15000000)["factor"] == 0.92
    assert q["exact"] == 19002.6 and q["final_annual_premium"] == 19003
    assert q["final_annual_premium_inr"] == "₹19,003"

    # how it differs from the base-rate premium
    d = q["difference_from_base"]
    assert d["base_rate_premium"] == 24300 and d["total_difference"] == -5297
    assert [st["effect"] for st in d["steps"]] == [-3645, -1652] and d["total_difference_pct"] == "-21.8%"

    # the other 38-year-old: same everything, standard class
    q2 = calculate_term_premium(38, "M", "NS", 15000000, 30, "standard")
    assert q2["final_annual_premium"] == 22356
    assert [st["effect"] for st in q2["difference_from_base"]["steps"]] == [0, -1944]

    # guardrails (Python, not the prompt)
    assert "maturity age 88" in refused(calculate_term_premium, 58, "M", "NS", 10000000, 30, "standard")
    assert "not a rated category" in refused(get_term_rate, 34, "M", "occasional smoker", 25)
    assert "Refer the case to underwriting" in refused(get_uw_class_factor, "rated")
    assert "not offered" in refused(get_term_rate, 40, "M", "NS", 27)
    assert "outside the approved range" in refused(get_high_sa_rebate, 120000000)
    assert "entry age 70" in refused(get_term_rate, 70, "F", "NS", 10)

    # 'why' support
    c = compare_term_rates(38, "M", 30)
    assert c["non_smoker_vs_smoker"] == {"non-smoker": 1.62, "smoker": 2.98}

    # batches
    for name, priced, referred in [("term_quotes_10.csv", 7, 3)]:
        ok = bad = 0
        with (APP / "scenarios" / name).open() as f:
            for r in csv.DictReader(f):
                try:
                    calculate_term_premium(int(r["age"]), r["sex"], r["smoker"],
                                           int(r["sum_assured"]), int(r["term"]), r["uw_class"])
                    ok += 1
                except ValueError:
                    bad += 1
        assert (ok, bad) == (priced, referred), (name, ok, bad)

    # the 31 March queue
    run = run_year_end_queue()
    assert (run["proposals"], run["priced"], run["priced_and_reconciled"], run["referred"]) == \
        (10000, 9744, 9651, 256)
    assert run["quoted_premium_mismatches"] == 93
    assert run["mismatches_by_likely_cause"] == {
        "quoted without the high sum assured rebate": 69,
        "quoted at standard class; underwriting approved preferred": 24}
    assert run["customers_overcharged_by_bank_quotes_total"] == "₹5,67,531"
    assert get_queue_result("ABC-TL-204715")["reconciles"] == "yes"
    assert list_queue_exceptions("referred", 3)["count"] == 256

    # annuity
    a = calculate_annuity(62, "female", "return of purchase price", 2500000)
    assert a["annual_income"] == 150575 and a["rate_per_lakh"] == 6023
    assert compare_annuity_options(62, "F", 2500000)["life"] == "₹2,10,325"
    assert "outside 40-85" in refused(calculate_annuity, 88, "M", "life", 1000000)
    assert "not offered" in refused(calculate_annuity, 60, "M", "joint life", 1000000)

    # document search
    assert search_policy_docs("Is the premium guaranteed for the full term?")["results"][0]["source"] \
        == "term_product :: Is the premium guaranteed?"

    print(f"ABC-TL-204715: {q['formula']}")
    print(f"               {q['plain_explanation']}")
    print(f"31 March queue: {run['priced']} priced, {run['referred']} referred, "
          f"{run['quoted_premium_mismatches']} quoted premiums wrong, {run['run_time_seconds']}s")
    print("ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
