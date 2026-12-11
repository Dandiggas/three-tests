"""Legacy pricing helpers. In production since 2019. Amounts are in pence."""


def parse_amount(text):
    if text is None:
        return 0
    t = text.strip().replace("£", "").replace(",", "")
    if t == "":
        return 0
    neg = t.startswith("-")
    if neg:
        t = t[1:]
    if "." in t:
        whole, frac = t.split(".", 1)
        frac = (frac + "00")[:2]
    else:
        whole, frac = t, "00"
    if whole == "":
        whole = "0"
    p = int(whole) * 100 + int(frac)
    return -p if neg else p


def apply_discount(pence, code):
    code = (code or "").upper().strip()
    if code.endswith("%"):
        pct = int(code[:-1])
        if pct > 100:
            pct = 100
        return pence - (pence * pct) // 100
    if code.startswith("OFF"):
        off = int(code[3:]) * 100
        return max(pence - off, 0)
    return pence


def total(lines, code=None):
    s = sum(parse_amount(q) for q in lines)
    return apply_discount(s, code)
