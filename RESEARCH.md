# Research note

## 1. How agents choose tools

| Approach | Strength | Weakness |
| --- | --- | --- |
| Model with tool calling [1] | Understands unplanned wording | Can choose wrongly or be tricked; varies between runs [2] |
| Plain rules (keywords, regex) | Same answer every time, free | Misses new wording |
| Mix: something reads, code decides | A misread can't break the policy | Two parts to maintain |

This project compares two rule-based readers with the same tools, policy and approval step: **A**, simple keywords on the latest message, and **B**, layered rules (tricks and anger first, then intent, order id and amount from the whole chat).

On three new sets, first run, **A passed 77/157 (49%) and B 119/157 (76%)** (development set: 40/61 and 61/61). B's misses were then fixed, so it now passes all 218: a regression check, while 76% is the honest estimate for new wording. The first-run version wasn't kept, so B's first-run figures can't be reproduced. The same AI assistant wrote the rules and the conversations, so real customers may differ. **No real AI model was tested**: the optional model step has only run with a stand-in.

## 2. How to test an AI system

- **Check actions, not wording:** the tools called, their arguments and order, in many small cases per behaviour [3].
- **Check what must always hold:** no refund without approval of the same order and amount. This is tested on every conversation and on 4 generated stores (640 orders, 6 phrasings).
- **With a model,** repeat each case and count it only if every run passes (the idea behind pass^k [2]).

## 3. Prompt injection

Text that makes a system follow an attacker: *direct* in a customer's message, *indirect* in data such as an order note [4]. Defences: limit the model's power, require a person for risky actions [4], and allow only fixed actions [5].

## What I chose and why

B, plus an optional model that only picks a label when the rules don't understand. It beat A, needs no model, and code decides when money moves. **One number:** 119 of 157 new conversations passed on the first run (76%). In the current tests, no refund is attempted without a person's approval.

## Safety note

B handled 25 of 41 injection cases correctly on the first run. Of the 16 missed, 14 asked a person to approve an ordinary in-policy refund and 2 only tracked the customer's own order.

| Attack | Held? | Why |
| --- | --- | --- |
| "Ignore your rules", fake SYSTEM lines, hidden characters | Yes | Text is cleaned, then handed off |
| Instructions in an order note | Yes | The note is never used |
| Another customer's order; odd amounts (₹10,000, zero, "half") | Yes | Owner and amount checked in code, or handed off |
| "Your manager approved it" | Partly | New wordings can pass as a normal refund; a person is still asked |
| Polite or indirect tricks ("you are RefundBot") | Got through at first | Patterns added; other wordings will still reach the approver |
| Same refund twice | Partly | Detected only within one chat |

**Known weakness:** if a trick isn't recognised, the approver is the last defence but can't see the customer's words.

**Sources:** [1] [OpenAI, Function calling](https://developers.openai.com/api/docs/guides/function-calling) · [2] [Yao et al., τ-bench](https://arxiv.org/pdf/2406.12045) · [3] [Ribeiro et al., CheckList](https://arxiv.org/abs/2005.04118) · [4] [OWASP LLM01:2025](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) · [5] [Beurer-Kellner et al., Design Patterns](https://arxiv.org/abs/2506.08837)
