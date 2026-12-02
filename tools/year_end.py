"""The 31 March year-end queue: price every proposal with the same tools, reconcile each one to
the premium the bank quoted, and keep an explanation for each that comes from its own build-up.

This is deliberately plain Python, not 10,000 model calls: the agent starts the run, reads the
summary and works the exceptions. Every explanation in the results file is generated from that
case's tool output, so no number in it was written by the model.
"""

import csv
import time
from collections import Counter
from pathlib import Path

from config import APP_DIR
from tools.formatting import inr, inr_short
from tools.term_pricing import calculate_term_premium

QUEUE = APP_DIR / "scenarios" / "term_proposals_31mar.csv"
RESULTS = APP_DIR / "runs" / "year_end_results.csv"
FIELDS = ["quote_id", "bank_partner", "case", "status", "premium", "quoted_premium", "reconciles",
          "difference_vs_quoted", "likely_cause", "explanation", "referral_reason"]


def _referral_category(msg: str) -> str:
    for key, label in [("maturity age", "maturity age above 85"), ("entry age", "entry age outside 18-65"),
                       ("Smoker status", "smoker status not rated (occasional, quit, chewing)"),
                       ("Underwriting class", "rated or sub-standard life"),
                       ("Sum assured", "sum assured outside ₹25 lakh-₹10 crore"),
                       ("not offered", "policy term not offered")]:
        if key in msg:
            return label
    return "other"


def _likely_cause(r: dict, priced: dict, quoted: int) -> str:
    """Diagnose a mismatch by re-pricing the two keying errors seen in practice."""
    args = (int(r["age"]), r["sex"], r["smoker"], int(r["sum_assured"]), int(r["term"]))
    if r["uw_class"] == "preferred" and \
            calculate_term_premium(*args, "standard")["final_annual_premium"] == quoted:
        return "quoted at standard class; underwriting approved preferred"
    if int(priced["final_annual_premium"] / priced["high_sa_rebate"] + 0.5) == quoted:
        return "quoted without the high sum assured rebate"
    return "not explained by a known keying error: investigate"


def run_year_end_queue() -> dict:
    """Runs the 31 March year-end issuance queue (10,000 term proposals from three bank
    partners) through the approved pricing tools in one pass: prices every proposal, refers every
    case outside the basis with its reason, reconciles each premium to the one the bank quoted,
    and writes a results file with a plain-English explanation per proposal built from that
    proposal's own build-up. Returns the counts, the referral reasons, the mismatches with their
    likely cause, and the run time. Use it for any question about the year-end or 31 March queue."""
    start = time.perf_counter()
    with QUEUE.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out, referred, causes = [], Counter(), Counter()
    total_premium = 0
    for r in rows:
        rec = {k: "" for k in FIELDS}
        rec.update(quote_id=r["quote_id"], bank_partner=r["bank_partner"],
                   quoted_premium=r["quoted_premium"])
        try:
            p = calculate_term_premium(int(r["age"]), r["sex"], r["smoker"], int(r["sum_assured"]),
                                       int(r["term"]), r["uw_class"])
        except ValueError as e:
            cat = _referral_category(str(e))
            referred[cat] += 1
            rec.update(status="REFERRED", referral_reason=f"{cat}: {e}",
                       case=f"{r['sex']}, {r['age']}, {r['smoker']}, {r['uw_class']}")
            out.append(rec)
            continue
        quoted = int(r["quoted_premium"])
        ok = quoted == p["final_annual_premium"]
        total_premium += p["final_annual_premium"]
        rec.update(status="PRICED", case=p["case"], premium=p["final_annual_premium"],
                   reconciles="yes" if ok else "NO",
                   difference_vs_quoted="" if ok else quoted - p["final_annual_premium"],
                   explanation=p["plain_explanation"])
        if not ok:
            rec["likely_cause"] = _likely_cause(r, p, quoted)
            causes[rec["likely_cause"]] += 1
        out.append(rec)
    RESULTS.parent.mkdir(exist_ok=True)
    with RESULTS.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(out)
    priced = [o for o in out if o["status"] == "PRICED"]
    mism = [o for o in priced if o["reconciles"] == "NO"]
    over = sum(int(o["difference_vs_quoted"]) for o in mism if int(o["difference_vs_quoted"]) > 0)
    return {
        "proposals": len(out),
        "priced": len(priced),
        "priced_and_reconciled": len(priced) - len(mism),
        "referred": sum(referred.values()),
        "referred_by_reason": dict(referred.most_common()),
        "quoted_premium_mismatches": len(mism),
        "mismatches_by_likely_cause": dict(causes.most_common()),
        "customers_overcharged_by_bank_quotes_total": inr(over),
        "examples_of_mismatches": [{k: o[k] for k in ("quote_id", "bank_partner", "premium",
                                                       "quoted_premium", "likely_cause")} for o in mism[:5]],
        "annual_premium_priced": inr_short(total_premium),
        "run_time_seconds": round(time.perf_counter() - start, 2),
        "results_file": str(RESULTS.relative_to(APP_DIR)),
        "how_to_trust_it": "Every premium is the same deterministic build-up as a single quote; every "
                           "explanation is generated from that case's own tool output; people review "
                           "the referred and mismatched cases, not 10,000 memos.",
    }


def _results() -> list:
    if not RESULTS.exists():
        run_year_end_queue()
    with RESULTS.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def get_queue_result(quote_id: str) -> dict:
    """Looks up one proposal from the 31 March queue run: status, premium, the premium the bank
    quoted, whether they reconcile, the likely cause of any mismatch, the explanation, or the
    referral reason. Runs the queue first if it has not been run."""
    qid = quote_id.strip().upper()
    for r in _results():
        if r["quote_id"] == qid:
            return r
    raise ValueError(f"{quote_id} is not in the 31 March queue.")


def list_queue_exceptions(kind: str = "mismatch", limit: int = 10) -> dict:
    """Lists exceptions from the 31 March queue run: kind='mismatch' for proposals whose quoted
    premium does not reconcile, kind='referred' for proposals outside the approved basis. These
    are the cases a person reviews."""
    rows = _results()
    if kind == "mismatch":
        sel = [r for r in rows if r["reconciles"] == "NO"]
        keep = ("quote_id", "bank_partner", "premium", "quoted_premium", "difference_vs_quoted", "likely_cause")
    elif kind == "referred":
        sel = [r for r in rows if r["status"] == "REFERRED"]
        keep = ("quote_id", "bank_partner", "case", "referral_reason")
    else:
        raise ValueError("kind must be 'mismatch' or 'referred'")
    return {"kind": kind, "count": len(sel), "showing": min(limit, len(sel)),
            "rows": [{k: r[k] for k in keep} for r in sel[:limit]]}
