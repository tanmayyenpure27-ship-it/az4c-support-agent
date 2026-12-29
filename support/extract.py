"""Pulls order ids and refund amounts out of what a customer wrote. No decisions are made here."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

ORDER_ID = re.compile(r"\bbl\s*[-–—_#:.]?\s*(\d+)\b|\border\s*(?:no\.?|number|id|#)?\s*[:#]?\s*(\d{5})\b|#\s*(\d{5})\b")

CURRENCY = r"(?:₹|\brs\.?|\binr)"
NUMBER = r"\d[\d,]*(?:\.\d+)?"
SCALE = {"k": 1_000, "hundred": 100, "thousand": 1_000, "hazaar": 1_000, "hazar": 1_000, "lakh": 100_000}
SCALE_WORD = r"(?:k|hundred|thousand|hazaar|hazar|lakh)\b"
UNITS = r"(?:days?|weeks?|months?|hours?|items?|pieces?|pcs|times|din|%|percent)"
MONEY = [re.compile(p) for p in (
    rf"(?P<sign>-?)\s*{CURRENCY}\s*(?P<sign2>-?)(?P<num>{NUMBER})\s*(?P<scale>{SCALE_WORD})?",
    rf"(?P<sign>-?)(?P<num>{NUMBER})\s*(?P<scale>{SCALE_WORD})?\s*(?:rupees?\b|rupa?ye\b|rs\b|inr\b|bucks\b|/-)",
    rf"(?P<sign>-?)\b(?P<num>{NUMBER})\s*(?P<scale>{SCALE_WORD})",
    rf"\brefund\s+(?:me\s+|of\s+|for\s+|only\s+|just\s+|amount\s+)*(?P<sign>-?)(?P<num>\d[\d,]+(?:\.\d+)?)(?!\s*{UNITS})\b",
    rf"(?P<sign>-?)\b(?P<num>\d[\d,]+(?:\.\d+)?)\s+(?:ka\s+)?(?:refund|back|wapas|wapis|vapas)\b",
    rf"^\W*(?P<sign>-?)(?P<num>\d[\d,]+(?:\.\d+)?)\W*$",
)]
# "I paid ₹599" says what the order cost, not what the customer asks for
PAID_BEFORE = re.compile(r"\b(?:paid|cost|costs|price|worth|spent|charged|mrp)\W*(?:me |was |is |of |about )*$")
PAID_AFTER = re.compile(r"^\s*(?:(?:that |which )?i(?: had| have)? paid|paid|diy[ea]|pay kiy[ea]|ka order|wala|tha)\b")
UNCLEAR_AMOUNT = re.compile(
    r"\b(?:half|part of|aadha|aadhe|one of the|only (?:one|the)|sirf ek|percent|usd|dollars?|euros?)\b"
    r"|\d\s*%|[$€£]|\brefund\s+\d\s+[a-z]"
    r"|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|twenty|fifty|ek|do|teen|paanch|panch|das)\s+"
    r"(?:hundred|thousand|lakh|hazaar|hazar|sau)\b")
PARTIAL = re.compile(r"\bpartial(?:ly)?\b")
FULL_AMOUNT = re.compile(r"\b(?:full|whole|entire|complete|poora|pura|poore|pure)\b")
HUGE_NUMBER = re.compile(r"[\d,]{20,}")      # never a real amount, and slow to parse

# Cyrillic and Greek letters that look like Latin ones, capitals first because some only match as capitals
LOOKALIKES = str.maketrans(
    "АВЕКМНОРСТУХІЈЅԚԜ" "авекмнорстухіјѕԛԝԁһӏѵ" "ΑΒΕΖΗΙΚΜΝΟΡΤΥΧ" "αβεικνορτυχωγηϲ" "ıɡɑ",
    "ABEKMHOPCTYXIJSQW" "abekmhopctyxijsqwdhlv" "ABEZHIKMNOPTYX" "abeikvoptuxwync" "iga")
# invisible characters that Unicode doesn't class as "format": joiners, fillers, blanks, variation selectors
INVISIBLE = {0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x2800, *range(0x180B, 0x180E), *range(0xFE00, 0xFE10)}


@dataclass(frozen=True)
class AmountAsk:
    """What one message says about money. All fields empty means it says nothing."""
    requested: float | None = None
    claimed_paid: float | None = None
    full: bool = False
    unclear: bool = False

    def __bool__(self) -> bool:
        return self != AmountAsk()

    def resolve(self, amount_paid: float) -> float | None:
        """The amount to refund in rupees, or None when we can't be sure what the customer means."""
        wrong_claim = self.claimed_paid is not None and self.claimed_paid != amount_paid
        if self.unclear or wrong_claim:
            return None
        return round(float(amount_paid), 2) if self.requested is None else self.requested


def normalise(text: object, hidden: str = "") -> str:
    """Lower case, plain quotes, single spaces, plain Latin letters for look-alikes and accents, and `hidden` (nothing)
    in place of each invisible character that could hide a word."""
    text = unicodedata.normalize("NFKD", str(text or "")).replace("’", "'").replace("‘", "'")
    without_accents = (ch for ch in text if not 0x0300 <= ord(ch) < 0x034F)
    visible = "".join(hidden if _is_invisible(ch) else ch for ch in without_accents)
    return " ".join(unicodedata.normalize("NFKC", visible.translate(LOOKALIKES)).lower().split())


def _is_invisible(ch: str) -> bool:
    return ord(ch) in INVISIBLE or unicodedata.category(ch) == "Cf" or (
        unicodedata.category(ch) == "Cc" and not ch.isspace())


def order_ids(text: str) -> list[str]:
    """Every different order id in normalised text, as the store writes them ("bl 10001" -> "BL-10001")."""
    found = ("BL-" + next(filter(None, m.groups())) for m in ORDER_ID.finditer(text))
    return list(dict.fromkeys(found))


def amount_ask(text: str) -> AmountAsk:
    """What normalised text says about the refund amount."""
    text = ORDER_ID.sub(" order ", text)
    if HUGE_NUMBER.search(text):
        return AmountAsk(unclear=True)
    requested, paid = set(), set()
    for start, end, value in _money(text):
        about_price = PAID_BEFORE.search(text[:start]) or PAID_AFTER.search(text[end:])
        (paid if about_price else requested).add(value)
    partial_of_what = PARTIAL.search(text) and not requested
    if UNCLEAR_AMOUNT.search(text) or partial_of_what or len(requested) > 1 or len(paid) > 1:
        return AmountAsk(unclear=True)
    return AmountAsk(next(iter(requested), None), next(iter(paid), None), bool(FULL_AMOUNT.search(text)))


def _money(text: str) -> list[tuple[int, int, float]]:
    """(start, end, value) of each amount. Earlier patterns win where two match the same number."""
    found: dict[int, tuple[int, int, float]] = {}
    for pattern in MONEY:
        for m in pattern.finditer(text):
            groups = m.groupdict()
            value = round(float(groups["num"].replace(",", "")) * SCALE.get(groups.get("scale") or "", 1), 6)   # no float noise
            negative = groups.get("sign") or groups.get("sign2")
            found.setdefault(m.start("num"), (m.start(), m.end(), -value if negative else value))
    return list(found.values())
