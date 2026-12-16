from env import World


def score_action(world: World, action: str, arg: str = "") -> float:
    """Explicit score: progress - energy cost - door risk."""
    if action == "pick":
        return 20.0
    if action == "drop" and world.agent == world.goal_tile:
        return 100.0

    directions = {
        "up": (0, -1), "down": (0, 1),
        "left": (-1, 0), "right": (1, 0),
    }
    dx, dy = directions[arg]
    nxt = (world.agent[0] + dx, world.agent[1] + dy)
    target = world.goal_tile
    if not world.carrying:
        targets = [
            position for position, item in world.items.items()
            if (item.endswith("_key") and item not in world.keys)
            or item == "parcel"
        ]
        if targets:
            target = min(
                targets,
                key=lambda position: abs(position[0] - nxt[0])
                + abs(position[1] - nxt[1]),
            )
    progress = -(
        abs(nxt[0] - target[0]) + abs(nxt[1] - target[1])
    )
    risk = 5.0 if nxt in world.doors and (
        f"{world.doors[nxt]}_key" not in world.keys
    ) else 0.0
    energy_cost = 1.0
    return progress - energy_cost - risk


def utility_run(world: World, limit: int = 40) -> dict:
    log = []
    for _ in range(limit):
        percept = world.look()
        if world.agent in world.items:
            action, arg = "pick", ""
        elif world.carrying and world.agent == world.goal_tile:
            action, arg = "drop", ""
        else:
            candidates = [
                ("move", direction)
                for direction in ("up", "down", "left", "right")
            ]
            action, arg = max(
                candidates,
                key=lambda candidate: score_action(world, *candidate),
            )
        out = world.act(action, arg)
        log.append({"percept": percept[:60], "action": f"{action} {arg}".strip(),
                    "result": out})
        if out == "DELIVERED":
            return {"ok": True, "steps": world.step, "log": log}
    return {"ok": False, "steps": world.step, "log": log}
