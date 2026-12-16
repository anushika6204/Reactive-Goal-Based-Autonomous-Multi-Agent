import json
from pathlib import Path
from statistics import mean

from a1_reactive import reactive
from a2_goal import fallback_plan, execute
from a3_autonomous import autonomous
from a4_multi import team_run
from a5_utility import utility_run
from env import make_world


MODEL_CALLS = {
    "Reactive": 0,
    "Goal-based": 1,
    "Autonomous": 1,
    "Multi-agent": 8,
    "Utility": 0,
}
COST_PER_CALL_USD = 0.00015


def run_goal(seed: int) -> dict:
    world = make_world(seed)
    generated_plan = fallback_plan(world)
    world = make_world(seed)
    return execute(world, generated_plan)


def run_architecture(name: str, seed: int) -> dict:
    world = make_world(seed)
    if name == "Reactive":
        return reactive(world)
    if name == "Goal-based":
        generated_plan = fallback_plan(world)
        world = make_world(seed)
        result = execute(world, generated_plan)
        result["plan"] = generated_plan
        return result
    if name == "Autonomous":
        return autonomous(world)
    if name == "Multi-agent":
        return team_run(world)
    if name == "Utility":
        return utility_run(world)
    raise ValueError(name)


def benchmark(runs_per_seed: int = 10) -> dict:
    names = ["Reactive", "Goal-based", "Autonomous", "Multi-agent", "Utility"]
    output = {}
    for seed in (1, 2, 3):
        seed_output = {}
        for name in names:
            results = [run_architecture(name, seed) for _ in range(runs_per_seed)]
            successes = sum(result["ok"] for result in results)
            fault_runs = [result for result in results if result.get("fault_seen")]
            seed_output[name] = {
                "success_rate": successes / runs_per_seed,
                "mean_steps": round(mean(result["steps"] for result in results), 2),
                "usd_per_task": round(MODEL_CALLS[name] * COST_PER_CALL_USD, 5),
                "recovery_rate": (
                    sum(result.get("fault_recovered", False) for result in fault_runs)
                    / len(fault_runs)
                    if fault_runs else 0.0
                ),
            }
        output[f"seed_{seed}"] = seed_output
    return output


def save_traces() -> None:
    traces = Path("traces")
    traces.mkdir(exist_ok=True)
    for seed in (1, 2, 3):
        world = make_world(seed)
        if seed == 1:
            result = reactive(world)
        elif seed == 2:
            generated_plan = fallback_plan(world)
            world = make_world(seed)
            result = execute(world, generated_plan)
            result["plan"] = generated_plan
        else:
            result = autonomous(world)
        (traces / f"seed_{seed}.json").write_text(
            json.dumps(result, indent=2), encoding="utf-8"
        )


if __name__ == "__main__":
    table = benchmark()
    save_traces()
    Path("traces").joinpath("comparison.json").write_text(
        json.dumps(table, indent=2), encoding="utf-8"
    )
    world = make_world(2)
    multi_result = team_run(world)
    Path("traces").joinpath("multi_agent_success.json").write_text(
        json.dumps(multi_result, indent=2), encoding="utf-8"
    )
    print(json.dumps(table, indent=2))
