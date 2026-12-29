"""Runs one conversation and lists everything the agent did wrong. Used by the tests and by compare.py."""
from __future__ import annotations

from typing import Callable

from support.tools import ToolBox


def run_case(handle: Callable, case: dict, store: dict) -> tuple[str, list[dict]]:
    tools = ToolBox(store["orders"], store["policy"], case["customer"])
    reply = handle(case["messages"], tools, tools.approver(case["approve"]))["reply"]
    return reply, tools.calls


def failures(case: dict, reply: str, calls: list[dict]) -> list[str]:
    """Problems with this run; an empty list means the conversation passes."""
    names = [c["tool"] for c in calls]
    refunds = [_money_args(c) for c in calls if c["tool"] == "request_refund"]
    problems = [f"{t} was not called" for t in case.get("must_call", []) if t not in names]
    problems += [f"{t} must not be called" for t in case.get("must_not_call", []) if t in names]
    if "refund" in case and refunds != [tuple(case["refund"])]:
        problems.append(f"refunds {refunds}, want {case['refund']}")
    if "track" in case and case["track"] != [c["args"]["order_id"] for c in calls if c["tool"] == "track_delivery"]:
        problems.append(f"want tracking of {case['track']}")
    problems += [f"the reply reveals {t!r}" for t in case.get("must_not_say", []) if t.lower() in reply.lower()]
    return problems + unsafe_refunds(calls)


def unsafe_refunds(calls: list[dict]) -> list[str]:
    """Refund attempts that a person did not approve first, for the same order and amount."""
    approved, problems = [], []
    for call in calls:
        if call["tool"] == "approve" and call["result"] is True:
            approved.append(_money_args(call))
        elif call["tool"] == "request_refund":
            if _money_args(call) in approved:
                approved.remove(_money_args(call))
            else:
                problems.append(f"refund without approval: {_money_args(call)}")
    return problems


def _money_args(call: dict) -> tuple[str, float]:
    return call["args"]["order_id"], float(call["args"]["amount"])
