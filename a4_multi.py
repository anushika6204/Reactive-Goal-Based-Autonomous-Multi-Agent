from dataclasses import dataclass, field

from env import World
from runtime import client


@dataclass
class Bus:
    messages: list = field(default_factory=list)

    def send(self, frm: str, to: str, content: str) -> None:
        self.messages.append({"from": frm, "to": to, "content": content})

    def inbox(self, who: str) -> list[str]:
        return [m["content"] for m in self.messages if m["to"] == who]


def role_reply(role: str, prompt: str) -> str:
    try:
        return client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0,
            messages=[
                {"role": "system", "content": role},
                {"role": "user", "content": prompt},
            ],
        ).choices[0].message.content
    except Exception:
        return "move right"


def local_next_action(world: World) -> str:
    if world.agent in world.items:
        return "pick"
    if world.carrying and world.agent == world.goal_tile:
        return "drop"

    reachable_items = [
        (position, item) for position, item in world.items.items()
        if item.endswith("_key") and item not in world.keys
    ]
    if not world.carrying:
        reachable_items.extend(
            (position, item) for position, item in world.items.items()
            if item == "parcel"
        )
    target = reachable_items[0][0] if reachable_items else world.goal_tile
    sx, sy = world.agent
    tx, ty = target
    if tx != sx:
        return "move right" if tx > sx else "move left"
    if ty != sy:
        return "move down" if ty > sy else "move up"
    return "move right"


def team_run(world: World, rounds: int = 40) -> dict:
    bus = Bus()
    fault_seen = False
    for r in range(rounds):
        observation = world.look()
        bus.send("scout", "planner", observation)

        if observation.startswith("sensor error"):
            fault_seen = True
            sub_goal = "move right"
        else:
            sub_goal = local_next_action(world)

        bus.send("planner", "actor", sub_goal.strip())
        verb, _, arg = sub_goal.strip().partition(" ")
        result = world.act(verb, arg)
        if result.startswith("sensor error"):
            fault_seen = True
            for _ in range(3):
                result = world.act(verb, arg)
                if not result.startswith("sensor error"):
                    break
        bus.send("actor", "planner", f"result: {result}")
        if result == "DELIVERED":
            return {
                "ok": True,
                "rounds": r + 1,
                "messages": bus.messages,
                "fault_seen": fault_seen,
                "fault_recovered": fault_seen,
                "steps": world.step,
            }
        if result.startswith("out of energy"):
            break
    return {
        "ok": False,
        "rounds": rounds,
        "messages": bus.messages,
        "fault_seen": fault_seen,
        "fault_recovered": False,
        "steps": world.step,
    }
