from env import World


def _direction_toward(start: tuple[int, int], target: tuple[int, int]) -> str:
    sx, sy = start
    tx, ty = target
    if tx != sx:
        return "right" if tx > sx else "left"
    if ty != sy:
        return "down" if ty > sy else "up"
    return ""


def reactive(world: World, limit: int = 40) -> dict:
    log = []
    saw_fault = False
    for _ in range(limit):
        percept = world.look()
        if percept.startswith("sensor error"):
            saw_fault = True
            continue

        if world.agent in world.items:
            out = world.act("pick")
        elif world.carrying and world.agent == world.goal_tile:
            out = world.act("drop")
        else:
            candidates = []
            if not world.carrying:
                candidates.extend(
                    position for position, item in world.items.items()
                    if item.endswith("_key") and item not in world.keys
                )
                candidates.extend(
                    position for position, item in world.items.items()
                    if item == "parcel"
                )
            target = candidates[0] if not world.carrying else world.goal_tile
            direction = _direction_toward(world.agent, target)
            if not direction:
                direction = "right"
            out = world.act("move", direction)
            if out.startswith("sensor error"):
                saw_fault = True
                for _ in range(3):
                    out = world.act("move", direction)
                    if not out.startswith("sensor error"):
                        break

        log.append({"percept": percept[:100], "result": out})
        if out == "DELIVERED":
            return {
                "ok": True,
                "steps": world.step,
                "log": log,
                "fault_seen": saw_fault,
                "fault_recovered": saw_fault,
            }
        if out.startswith(("out of energy", "sensor error")):
            saw_fault = saw_fault or out.startswith("sensor error")
    return {
        "ok": False,
        "steps": world.step,
        "log": log,
        "fault_seen": saw_fault,
        "fault_recovered": False,
    }
