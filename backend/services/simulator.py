"""Strategy Simulator.

Answers hypothetical business questions (e.g. 'What might happen if we reduce
our subscription price by 15%?') using remembered competitor behavior to generate
plausible scenarios, risks and recommended responses.

All outputs are explicitly labeled hypothetical. The simulator does NOT access
real market data and does NOT predict actual outcomes.
"""
from __future__ import annotations


from backend.services.analyst import Analyst
from backend.storage.memory import MemoryManager


class Simulator:
    def __init__(self, analyst: Analyst, memory: MemoryManager):
        self.analyst = analyst
        self.m = memory

    def simulate(self, scenario: str) -> dict:
        question = (
            "HYPOTHETICAL STRATEGY SIMULATION (not a real forecast): "
            + scenario
            + "\n\nUsing only the remembered competitor behavior and historical "
            "evidence, describe plausible scenarios, risks and recommended "
            "responses. Clearly label everything as hypothetical and state the "
            "evidence each scenario rests on. Do not present any outcome as certain."
        )
        result = self.analyst.analyze(question, memory_on=True)
        return {
            "scenario": scenario,
            "hypothetical": True,
            "answer": result.answer,
            "evidence": result.evidence,
            "retrieved_memories": [
                {"text": m.text, "type": m.type, "date": m.occurred_start} for m in result.retrieved_memories
            ],
            "response_ms": result.response_ms,
            "error": result.error,
            "warning": result.warning,
        }
