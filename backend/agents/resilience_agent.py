"""Local Strands agent over the synthetic appointment planning model."""
import json
import os
import sys
import time
from backend.engine.simulation import simulate_winter, SCENARIOS
from backend.engine.optimizer import optimize_budget

MODEL = "qwen3:4b"
HOST = os.getenv("BACKUPPROOF_OLLAMA_HOST", "http://127.0.0.1:11434")


class AgentIncomplete(RuntimeError):
    pass


def strands_runner(prompt, functions):
    from strands import Agent, tool
    from strands.models.ollama import OllamaModel
    import sys

    class LocalModel(OllamaModel):
        def format_request(self, *args, **kwargs):
            request = super().format_request(*args, **kwargs)
            self.request_count = getattr(self, "request_count", 0) + 1
            if self.request_count > 5:
                raise RuntimeError("Agent exceeded five model requests; stopping safely")
            request["think"] = False
            print(f"Strands model request {self.request_count}: think=False, generation cap=1536",
                  file=sys.stderr, flush=True)
            return request

    model = LocalModel(host=HOST, model_id=MODEL, temperature=0.0,
                       max_tokens=1536, additional_args={"think": False},
                       options={"num_ctx": 8192})
    agent = Agent(
        model=model,
        tools=[tool(function) for function in functions],
        callback_handler=None,
        system_prompt=("For a fictional appointment planning assessment, call each of the two "
                       "provided tools once. After both return, give one short sentence using "
                       "only their results. No clinical or real-world safety claims. No extra analysis.")
    )
    return str(agent(prompt + "\n/no_think"))


def run_assessment(scenario="cold_fog", budget_inr=200000, prep_days=14,
                   runner=None):
    if scenario not in SCENARIOS:
        raise ValueError("Unknown scenario")
    if not 0 <= budget_inr <= 2000000 or not 0 <= prep_days <= 90:
        raise ValueError("Invalid planning constraints")
    trace = []
    results = {}

    def record(name, calculation):
        if name not in results:
            print(f"Tool started: {name}", file=sys.stderr, flush=True)
            start = time.perf_counter()
            value = calculation()
            print(f"Tool completed: {name}", file=sys.stderr, flush=True)
            results[name] = value
            trace.append({"tool": name, "status": "completed",
                          "duration_ms": round((time.perf_counter()-start)*1000, 2),
                          "output": value})
        return json.dumps(results[name], ensure_ascii=False)

    def assess_winter_coverage() -> str:
        """Calculate baseline appointment coverage for the selected synthetic winter scenario."""
        return record("assess_winter_coverage", lambda: simulate_winter(scenario)["summary"])

    def recommend_budget_plan() -> str:
        """Solve the fixed budget and preparation time constraints using OR-Tools."""
        def calculate():
            data = optimize_budget(scenario, budget_inr, prep_days)
            return {key: data[key] for key in (
                "solver_status", "budget_inr", "prep_days", "spent_inr",
                "remaining_budget_inr", "baseline_coverage", "optimized_coverage",
                "additional_slots_covered", "selected_actions")}
        return record("recommend_budget_plan", calculate)

    prompt = (f"Assess synthetic scenario {scenario} with budget INR {budget_inr} "
              f"and {prep_days} preparation days. Call assess_winter_coverage "
              "and recommend_budget_plan exactly once each before answering. "
              "Then summarize the tool results in at most three short sentences.")
    summary = (runner or strands_runner)(prompt, [assess_winter_coverage, recommend_budget_plan])
    if set(results) != {"assess_winter_coverage", "recommend_budget_plan"}:
        raise AgentIncomplete("Agent did not execute both required tools")
    return {"framework": "AWS Strands Agents", "model": MODEL, "mode": "local",
            "scenario": scenario, "status": "completed", "trace": trace,
            "results": results, "agent_summary": str(summary),
            "limitation": "Synthetic planning estimates. AI summary is unverified; tool results are authoritative within the model. No Bedrock invocation."}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", choices=SCENARIOS, default="cold_fog")
    parser.add_argument("--budget", type=int, default=200000)
    parser.add_argument("--prep-days", type=int, default=14)
    args = parser.parse_args()
    print(json.dumps(run_assessment(args.scenario, args.budget, args.prep_days), ensure_ascii=False))
