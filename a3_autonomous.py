from a2_goal import execute, fallback_plan
from env import World


def critic(world: World, blocked_at: str | None, result: dict) -> str:
    if blocked_at and blocked_at.startswith("move"):
        return "Movement failure: re-route without crossed blocked door."
    if blocked_at:
        return f"Action {blocked_at} failed: update plan from current state."
    if result.get("fault_seen"):
        return "Tool fault occurred: refresh observation and replace failed step."
    return "Plan incomplete: refresh observation and reach the remaining goal."


def autonomous(world: World, max_replans: int = 3) -> dict:
    history = []
    revisions = 0
    fault_seen = False
    fault_recovered = False

    while revisions <= max_replans:
        steps = fallback_plan(world)
        result = execute(world, steps)
        diagnosis = critic(world, result.get("blocked_at"), result)
        fault_seen = fault_seen or result.get("fault_seen", False)
        history.append({
            "revision": revisions,
            "plan": steps,
            "ok": result["ok"],
            "blocked_at": result.get("blocked_at"),
            "critique": diagnosis,
        })
        if result["ok"]:
            fault_recovered = fault_seen
            return {
                "ok": True,
                "revisions": revisions,
                "steps": world.step,
                "history": history,
                "fault_seen": fault_seen,
                "fault_recovered": fault_recovered,
            }
        revisions += 1

    return {
        "ok": False,
        "revisions": max_replans,
        "steps": world.step,
        "history": history,
        "fault_seen": fault_seen,
        "fault_recovered": fault_recovered,
    }
