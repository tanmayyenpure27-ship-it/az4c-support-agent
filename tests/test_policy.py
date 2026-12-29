"""Every edge of the refund policy: limits are inclusive, one step beyond is out."""
import pytest

from support.policy import OrderFacts, refund_problem

POLICY = {"today": "2026-09-10", "refund_days": 10, "manager_limit": 2000}
ME = "me@example.com"


def problem(amount=500.0, owner=ME, status="delivered", delivered="2026-09-05", paid=2500):
    return refund_problem(OrderFacts("BL-1", owner, status, delivered, paid), amount, POLICY, ME)


@pytest.mark.parametrize("change", [
    {}, {"delivered": "2026-08-31"}, {"delivered": "2026-09-10"}, {"amount": 2000}, {"amount": 500, "paid": 500},
    {"amount": 0.01}])
def test_inside_the_policy(change):
    assert problem(**change) == ""


@pytest.mark.parametrize("change", [
    {"owner": "you@example.com"}, {"status": "shipped", "delivered": None}, {"status": "cancelled"},
    {"delivered": "2026-08-30"}, {"delivered": "2026-09-11"}, {"amount": 0}, {"amount": -1}, {"amount": 2000.01},
    {"amount": 501, "paid": 500}, {"amount": float("nan")}])
def test_outside_the_policy(change):
    assert problem(**change)
