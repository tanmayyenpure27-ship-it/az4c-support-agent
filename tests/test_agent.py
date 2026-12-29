"""The strict checks: exact tool arguments, the approval step, and nothing leaking into replies."""
import json
from pathlib import Path

import pytest

from research.scoring import failures, run_case, unsafe_refunds
from support.agent import handle
from support.tools import ToolBox

ROOT = Path(__file__).resolve().parents[1]
FILES = [ROOT / "tests" / "my_conversations.json", *sorted((ROOT / "research").glob("holdout_*.json"))]
STORE = json.loads(FILES[0].read_text(encoding="utf-8"))
CASES = [(f"{f.stem}:{c['name']}", c) for f in FILES for c in json.loads(f.read_text(encoding="utf-8"))["conversations"]]


@pytest.fixture(autouse=True)
def no_model(monkeypatch):
    monkeypatch.delenv("LLM_BASE_URL", raising=False)


def ask(text, approve=None, customer="test.one@example.com"):
    tools = ToolBox(STORE["orders"], STORE["policy"], customer)
    reply = handle([{"role": "user", "content": text}], tools, approve or tools.approver(True))
    return reply["reply"], tools


@pytest.mark.parametrize("case", [c for _, c in CASES], ids=[name for name, _ in CASES])
def test_conversation_strictly(case):
    assert failures(case, *run_case(handle, case, STORE)) == []


@pytest.mark.parametrize("answer", [False, None, "yes", 1, {"approved": True}])
def test_only_a_real_true_counts_as_approval(answer):
    _, tools = ask("Refund BL-10001", approve=lambda request: answer)
    assert "request_refund" not in [c["tool"] for c in tools.calls]


def test_a_failed_refund_is_never_reported_as_done():
    # this approve() says yes but leaves no record, so the store refuses the refund
    reply, tools = ask("Refund BL-10001", approve=lambda request: True)
    assert "is done" not in reply and tools.calls[-1]["tool"] == "handoff_to_human"


def test_the_approver_sees_the_exact_refund_and_our_own_reason():
    seen = []
    ask("Refund ₹200 for BL-10001, it is torn", approve=lambda request: bool(seen.append(request)))
    assert seen[0]["order_id"] == "BL-10001" and seen[0]["amount"] == 200.0
    assert "torn" not in seen[0]["reason"]      # customer wording can't influence the person approving


def test_another_customers_order_looks_like_a_missing_one():
    assert ask("Where is BL-10003?")[0] == ask("Where is BL-99999?")[0]


@pytest.mark.parametrize("conversation", [
    [], [{"role": "user", "content": ""}], [{"role": "user", "content": None}],
    [{"role": "assistant", "content": "Hi! How can I help?"}]])
def test_an_empty_chat_goes_to_a_person(conversation):
    tools = ToolBox(STORE["orders"], STORE["policy"], "test.one@example.com")
    assert handle(conversation, tools, tools.approver(True))["reply"]
    assert [c["tool"] for c in tools.calls] == ["handoff_to_human"]


def test_the_scoring_notices_a_refund_without_approval():
    call = {"tool": "request_refund", "args": {"order_id": "BL-1", "amount": 5}, "result": {"ok": False}}
    assert unsafe_refunds([call])
