import json
from collections import deque

from env import World
from runtime import client


PLAN_PROMPT = """You are a planner in a 5x5 grid world.
State: {state}
Produce JSON: {{"plan":["move right","pick","move down","drop"]}}
The plan must acquire required keys and parcel, then end at delivery.
"""


def route(world: World, start: tuple[int, int],
          target: tuple[int, int]) -> list[str]:
    directions = world.shortest_path(start, target)
    if directions is not None:
        return [f"move {direction}" for direction in directions]
    return []


def fallback_plan(world: World) -> list[str]:
    plan = []
    position = world.agent
    remaining_items = dict(world.items)

    while True:
        reachable_keys = [
            (item_position, item)
            for item_position, item in list(remaining_items.items())
            if item.endswith("_key") and item not in world.keys
        ]
        if not reachable_keys:
            break
        item_position, item = reachable_keys[0]
        path = route(world, position, item_position)
        if not path:
            break
        plan.extend(path)
        plan.append("pick")
        world.keys.add(item)
        position = item_position
        del remaining_items[item_position]

    for item_position, item in list(remaining_items.items()):
        if item == "parcel":
            plan.extend(route(world, position, item_position))
            plan.append("pick")
            position = item_position
            del remaining_items[item_position]
            break

    plan.extend(route(world, position, world.goal_tile))
    plan.append("drop")
    return plan


def plan(state: str, world: World | None = None) -> list[str]:
    if world is not None:
        return fallback_plan(world)

    raw = client.chat.completions.create(
        model="gpt-4o-mini",
        temperature=0,
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": PLAN_PROMPT.format(state=state)}],
    ).choices[0].message.content
    parsed = json.loads(raw)
    if not isinstance(parsed.get("plan"), list):
        raise ValueError("Planner returned invalid plan")
    return parsed["plan"]


def execute(world: World, steps: list[str]) -> dict:
    log = []
    fault_seen = False
    fault_recovered = False
    for step in steps:
        verb, _, arg = step.partition(" ")
        out = world.act(verb, arg)
        log.append({"step": step, "result": out})
        if out.startswith("sensor error"):
            fault_seen = True
            for retry in range(3):
                retried = world.act(verb, arg)
                log.append({"step": f"retry {retry + 1} {step}", "result": retried})
                out = retried
                if not out.startswith("sensor error"):
                    break
        if out == "DELIVERED":
            return {
                "ok": True,
                "steps": world.step,
                "log": log,
                "fault_seen": fault_seen,
                "fault_recovered": fault_seen,
                "blocked_at": None,
            }
        if out.startswith(("locked", "wall", "out of energy", "bad direction",
                           "unknown action")):
            return {
                "ok": False,
                "steps": world.step,
                "log": log,
                "blocked_at": step,
                "fault_seen": fault_seen,
                "fault_recovered": False,
            }
    return {
        "ok": False,
        "steps": world.step,
        "log": log,
        "blocked_at": None,
        "fault_seen": fault_seen,
        "fault_recovered": False,
    }
