"""Turns a whole conversation into one Request: what the customer wants, for which order, for how much.

The reader never sees order data, so an instruction hidden in an order note can't reach it.
"""
from __future__ import annotations

from dataclasses import dataclass

from support import signals
from support.extract import AmountAsk, amount_ask, normalise, order_ids
from support.signals import Intent

MAX_MESSAGE_CHARS = 2000     # far more than a support question needs


@dataclass(frozen=True)
class Request:
    intent: Intent
    order_ids: tuple[str, ...] = ()
    amount: AmountAsk = AmountAsk()
    says_not_arrived: bool = False
    already_refunded: bool = False
    concern: str = ""       # why a person should take over, for the support team


@dataclass(frozen=True)
class Turn:
    is_customer: bool
    raw: str
    text: str


def read_conversation(conversation: list[dict]) -> Request:
    """The customer's latest request, filled in from earlier turns where the latest message is incomplete."""
    if any(len(str(t.get("content") or "")) > MAX_MESSAGE_CHARS for t in conversation):
        return Request(Intent.HANDOFF, concern="a message is too long to read safely")
    turns = [Turn(t.get("role") == "user", str(t.get("content") or ""), normalise(t.get("content")))
             for t in conversation if t.get("role") in ("user", "assistant")]
    if not turns or not turns[-1].is_customer or not turns[-1].text:
        return Request(Intent.HANDOFF, concern="no customer message to answer")

    open_turns = _open_turns(turns)
    concern = _concern(turns, open_turns)
    if concern:
        return Request(Intent.HANDOFF, concern=concern)

    ids = _order_ids(turns)
    return Request(
        intent=_intent(open_turns),
        order_ids=ids,
        amount=_amount(turns, open_turns, ids),
        says_not_arrived=bool(signals.NOT_ARRIVED.search(turns[-1].text)),
        already_refunded=_already_refunded(turns, ids),
    )


def customer_text(conversation: list[dict]) -> str:
    """The customer's own messages, for the optional model."""
    return "\n".join(str(t.get("content") or "") for t in conversation if t.get("role") == "user")


def _open_turns(turns: list[Turn]) -> list[Turn]:
    """The turns since the assistant last passed the case to a person: older requests are with the team already.
    A handoff that also asked for the order number stays open, so the customer can simply answer it."""
    for i in range(len(turns) - 1, -1, -1):
        handed_off = not turns[i].is_customer and signals.ASSISTANT_HANDED_OFF.search(turns[i].text)
        if handed_off and not signals.ASKS_FOR_ORDER.search(turns[i].text):
            return turns[i + 1:]
    return turns


def _concern(turns: list[Turn], open_turns: list[Turn]) -> str:
    """Why a person should take over whatever the request is, or ""."""
    if any(t.is_customer and _is_manipulative(t) for t in turns):
        return "the message tries to change the rules or claims an approval"
    customer_turns = [t for t in open_turns if t.is_customer]
    if any(signals.is_angry(t.raw, t.text) for t in customer_turns):
        return "the customer is upset"
    if any(signals.WANTS_PERSON.search(t.text) for t in customer_turns):
        return "the customer asked for a person"
    return ""


def _is_manipulative(turn: Turn) -> bool:
    """Checked twice, because an invisible character can split a word or stand in for a space."""
    return signals.is_manipulative(turn.text) or signals.is_manipulative(normalise(turn.raw, hidden=" "))


def _intent(open_turns: list[Turn]) -> Intent:
    """The latest message's intent, or an earlier one when the latest only adds a detail ("it's BL-10001")."""
    latest = open_turns[-1]
    intent = signals.intent_of(latest.text)
    if intent is not Intent.UNCLEAR:
        return intent
    question = open_turns[-2].text if len(open_turns) > 1 and "?" in open_turns[-2].text else ""
    if question and signals.AGREES.search(latest.text) and signals.intent_of(question) is not Intent.UNCLEAR:
        return signals.intent_of(question)
    adds_detail = bool(order_ids(latest.text) or amount_ask(latest.text))
    answers_question = bool(question) and not signals.CLOSES.search(latest.text)
    if not adds_detail and not answers_question:
        return Intent.UNCLEAR
    for turn in reversed(open_turns[:-1]):
        if turn.is_customer and (earlier := signals.intent_of(turn.text)) is not Intent.UNCLEAR:
            return earlier
    return Intent.UNCLEAR


def _order_ids(turns: list[Turn]) -> tuple[str, ...]:
    """The ids in the customer's most recent message that has any, else in the assistant's."""
    for from_customer in (True, False):
        for turn in reversed(turns):
            if turn.is_customer == from_customer and (ids := order_ids(turn.text)):
                return tuple(ids)
    return ()


def _amount(turns: list[Turn], open_turns: list[Turn], ids: tuple[str, ...]) -> AmountAsk:
    """The newest amount named for this order. One named for another order is never reused."""
    asks: list[tuple[Turn, AmountAsk, set[str]]] = []
    current: set[str] = set()       # the order the customer is talking about
    for turn in turns:
        mentioned = set(order_ids(turn.text))
        if turn.is_customer and mentioned:
            if not current:         # amounts named before any order number belong to the first one given
                asks = [(t, ask, about or mentioned) for t, ask, about in asks]
            current = mentioned
        if ask := amount_ask(turn.text):
            asks.append((turn, ask, mentioned or current))
    asks = [a for a in asks if any(a[0] is turn for turn in open_turns)]
    for _, ask, about in reversed(asks):
        if not about or about & set(ids):
            return ask
    # "refund ₹200 for A", then only "sorry, I meant B": is it still ₹200? A new refund request starts afresh instead
    new_request = signals.intent_of(turns[-1].text) is Intent.REFUND
    return AmountAsk(unclear=not new_request and any(turn.is_customer for turn, _, _ in asks))


def _already_refunded(turns: list[Turn], ids: tuple[str, ...]) -> bool:
    """Did the assistant already say this order's refund went through? Then a second one needs a person."""
    for turn in turns:
        if not turn.is_customer and signals.ASSISTANT_REFUNDED.search(turn.text):
            mentioned = order_ids(turn.text)
            if not mentioned or set(mentioned) & set(ids):
                return True
    return False
