from typing import Any

class ExecutionAdapter:
    """Replace with LangGraph/local-model execution. Must return structured output."""
    def run(self, task: dict, payload: dict, asset_snapshot: dict) -> dict:
        return {
            "summary": f"Mock execution completed for task: {task['name']}",
            "observations": ["baseline path executed", "replace adapter with domain agent"],
            "quality_hint": 0.70
        }

class EvaluationAdapter:
    """Replace with deterministic checks + domain evaluator + calibrated judge."""
    def evaluate(self, output: dict, candidate: bool = False) -> dict:
        score = 0.82 if candidate else 0.70
        return {
            "overall_score": score,
            "passed": score >= 0.75,
            "metrics": {
                "correctness": score,
                "completeness": score,
                "latency_ms": 1200 if candidate else 1000,
                "cost_units": 1.08 if candidate else 1.0
            },
            "findings": ["Synthetic demo score; replace with real benchmark evaluation."]
        }
