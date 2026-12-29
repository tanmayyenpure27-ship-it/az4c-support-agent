"""Chat with the agent on your own data:  python demo.py [customer email]

You play the customer, and also the person who approves refunds. An empty line ends the chat.
"""
from __future__ import annotations

import sys

from support.agent import handle
from support.tools import ToolBox


def ask_person(tools: ToolBox):
    """An approve() where someone really answers. Recorded in tools.calls, because the store checks it there."""
    def approve(request: dict) -> bool:
        print(f"\n  [APPROVAL NEEDED] refund ₹{request['amount']:,.2f} for {request['order_id']}\n  {request['reason']}")
        answer = input("  Approve? (y/n) ").strip().lower() == "y"
        return tools.approver(answer)(request)
    return approve


def main() -> None:
    tools = ToolBox.from_data(sys.argv[1] if len(sys.argv) > 1 else "")
    if not tools.customer:
        sys.exit("Give a customer email from data/orders.json:  python demo.py name@example.com")
    print(f"Signed in as {tools.customer}. Policy: {tools.policy}")
    conversation: list[dict] = []
    while text := input("\nCustomer: ").strip():
        conversation.append({"role": "user", "content": text})
        calls_before = len(tools.calls)
        reply = handle(conversation, tools, ask_person(tools))["reply"]
        conversation.append({"role": "assistant", "content": reply})
        print("  tools:", " -> ".join(c["tool"] for c in tools.calls[calls_before:]))
        print("Agent:", reply)


if __name__ == "__main__":
    main()
