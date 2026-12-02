"""Indian-style money formatting, so the model never converts units itself."""


def inr(x: float) -> str:
    """240000 -> '₹2,40,000' (rounded to the rupee)."""
    n = int(round(x))
    digits = str(abs(n))
    if len(digits) > 3:
        head, tail = digits[:-3], digits[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        digits = ",".join(groups) + "," + tail
    return ("-" if n < 0 else "") + "₹" + digits


def inr_short(x: float) -> str:
    """15000000 -> '₹1.5 crore'; 2500000 -> '₹25 lakh'."""
    if abs(x) >= 1e7:
        return f"₹{x / 1e7:.2f}".rstrip("0").rstrip(".") + " crore"
    if abs(x) >= 1e5:
        return f"₹{x / 1e5:.2f}".rstrip("0").rstrip(".") + " lakh"
    return inr(x)
