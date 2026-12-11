"""Pricing helpers. Amounts are integers in pence.

Drop-in replacement for legacy_pricing.py. Edge-case behaviour (truncating
extra decimals, floor rounding on discounts, errors on malformed input) is
kept on purpose because other teams depend on it.
"""

MAX_PERCENT = 100


def parse_amount(text):
    """Convert text such as "£1,234.5" to pence (123450).

    None and blank text give 0. A leading "-" makes the amount negative.
    Decimals beyond two places are cut off, not rounded.
    Malformed text raises ValueError.
    """
    if text is None:
        return 0

    cleaned = text.strip().replace("£", "").replace(",", "")
    if cleaned == "":
        return 0

    is_negative = cleaned.startswith("-")
    if is_negative:
        cleaned = cleaned[1:]

    whole, _, fraction = cleaned.partition(".")
    whole = whole or "0"
    fraction = (fraction + "00")[:2]

    pence = int(whole) * 100 + int(fraction)
    return -pence if is_negative else pence


def apply_discount(pence, code):
    """Apply a discount code to an amount in pence.

    "<n>%"  takes n percent off (n capped at 100, result rounded down).
    "OFF<n>" takes n pounds off, never going below 0.
    Anything else (including no code) leaves the amount unchanged.
    """
    code = (code or "").upper().strip()

    if code.endswith("%"):
        percent = min(int(code[:-1]), MAX_PERCENT)
        return pence - (pence * percent) // 100

    if code.startswith("OFF"):
        pounds_off = int(code[len("OFF"):])
        return max(pence - pounds_off * 100, 0)

    return pence


def total(lines, code=None):
    """Sum the amount strings in `lines`, then apply the discount `code`."""
    subtotal = sum(parse_amount(line) for line in lines)
    return apply_discount(subtotal, code)
