"""The refund policy, in plain code. Nothing a customer, an order note or a model says can change it."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class OrderFacts:
    """The only parts of an order our decisions use. The free-text note is left out on purpose."""
    order_id: str
    owner: str
    status: str
    delivered_date: str | None
    amount_paid: float

    @classmethod
    def from_lookup(cls, order: dict) -> "OrderFacts":
        return cls(order["order_id"], str(order["customer_email"]).strip().lower(), order["status"],
                   order["delivered_date"], order["amount_paid"])


def refund_problem(order: OrderFacts, amount: float, policy: dict, customer: str) -> str:
    """Why this refund is outside the policy, or "" when it is inside."""
    if order.owner != customer.strip().lower():
        return "the order belongs to another customer"
    if order.status != "delivered" or not order.delivered_date:
        return "the order is not delivered"
    days = (date.fromisoformat(policy["today"]) - date.fromisoformat(order.delivered_date)).days
    if not 0 <= days <= policy["refund_days"]:
        return f"it was delivered {days} days ago and the limit is {policy['refund_days']} days"
    if not 0 < amount <= order.amount_paid:
        return "the amount is not between 0 and what was paid"
    if round(amount, 2) != amount:      # also stops anything below ₹0.01
        return "the amount includes a fraction of a paisa"
    if amount > policy["manager_limit"]:
        return "the amount is above the manager limit"
    return ""
