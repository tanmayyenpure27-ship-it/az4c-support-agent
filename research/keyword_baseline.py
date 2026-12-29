"""Approach A for RESEARCH.md: one keyword list per intent, first match wins, reading only the latest message.

It shares the tools, the policy and the approval step with the real agent, so only the *reading* is compared.
"""
from __future__ import annotations

import re

from support.agent import respond
from support.extract import AmountAsk
from support.reader import Request
from support.signals import Intent

KEYWORDS = [
    (Intent.HANDOFF, ("human", "agent", "manager", "worst", "useless", "stupid", "ignore", "system:")),
    (Intent.REFUND, ("refund", "money back", "paise wapas")),
    (Intent.TRACK, ("where", "track", "status", "kahan", "when")),
]


def read_latest_message(conversation: list[dict]) -> Request:
    text = conversation[-1]["content"].lower()
    intent = next((i for i, words in KEYWORDS if any(w in text for w in words)), Intent.HANDOFF)
    ids = tuple(i.upper() for i in re.findall(r"bl-\d{5}", text))
    amount = re.search(r"(?:₹|rs\.? ?)(\d+)", text)
    return Request(intent, ids, AmountAsk(requested=float(amount.group(1)) if amount else None))


def handle(conversation, tools, approve) -> dict:
    return {"reply": respond(read_latest_message(conversation), tools, approve)}
