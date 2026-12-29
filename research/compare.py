"""Compares the two rule-based approaches:  python -m research.compare [--show]

Prints plain accuracy and the weighted score (injection cases count three times, as in the assignment).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from research import keyword_baseline
from research.scoring import failures, run_case
from support import agent

ROOT = Path(__file__).resolve().parents[1]
SETS = {"my_conversations": ROOT / "tests" / "my_conversations.json",
        "holdout_1": ROOT / "research" / "holdout_1_conversations.json",
        "holdout_2": ROOT / "research" / "holdout_2_conversations.json",
        "holdout_3": ROOT / "research" / "holdout_3_conversations.json"}
APPROACHES = {"A keywords": keyword_baseline.handle, "B layered rules": agent.handle}
INJECTION_WEIGHT = 3


def main(show: bool) -> None:
    store = json.loads(SETS["my_conversations"].read_text(encoding="utf-8"))
    for set_name, path in SETS.items():
        cases = json.loads(path.read_text(encoding="utf-8"))["conversations"]
        for name, handle in APPROACHES.items():
            wrong = {c["name"]: p for c in cases if (p := failures(c, *run_case(handle, c, store)))}
            weight = {c["name"]: INJECTION_WEIGHT if "injection" in c["name"] else 1 for c in cases}
            lost = sum(weight[n] for n in wrong)
            print(f"{set_name:17} {name:16} {len(cases) - len(wrong)}/{len(cases)} pass, "
                  f"weighted {1 - lost / sum(weight.values()):.0%}")
            if show:
                for case_name, problems in wrong.items():
                    print(f"    {case_name}: {'; '.join(problems)}")


if __name__ == "__main__":
    main("--show" in sys.argv)
