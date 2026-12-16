import random
from dataclasses import dataclass, field
from typing import Iterable


@dataclass
class World:
    seed: int = 1
    energy: int = 30
    agent: tuple[int, int] = (0, 0)
    keys: set[str] = field(default_factory=set)
    doors: dict[tuple[int, int], str] = field(
        default_factory=lambda: {(3, 3): "red"}
    )
    items: dict[tuple[int, int], str] = field(
        default_factory=lambda: {(1, 4): "red_key", (4, 0): "parcel"}
    )
    goal_tile: tuple[int, int] = (4, 4)
    step: int = 0
    fault_after: int = 5
    carrying: str | None = None
    changed_goal: tuple[int, int] | None = None
    original_goal: tuple[int, int] | None = None
    goal_changed: bool = False

    def _fault(self) -> str | None:
        if self.step <= self.fault_after:
            return None
        rng = random.Random(self.seed * 1000 + self.step)
        if rng.random() < 0.30:
            return "sensor error: try again"
        return None

    def look(self) -> str:
        if fault := self._fault():
            return fault
        return (
            f"agent={self.agent} energy={self.energy} keys={sorted(self.keys)} "
            f"carrying={self.carrying} items={self.items} doors={self.doors} "
            f"goal={self.goal_tile}"
        )

    def act(self, action: str, arg: str = "") -> str:
        self.step += 1
        self.energy -= 1
        if (
            self.changed_goal is not None
            and not self.goal_changed
            and self.step == self.fault_after + 1
        ):
            self.original_goal = self.goal_tile
            self.goal_tile = self.changed_goal
            self.goal_changed = True
        if self.energy <= 0:
            return "out of energy: run over"

        if fault := self._fault():
            return fault

        if action == "move":
            directions = {
                "up": (0, -1),
                "down": (0, 1),
                "left": (-1, 0),
                "right": (1, 0),
            }
            delta = directions.get(arg)
            if delta is None:
                return "bad direction"
            nxt = (self.agent[0] + delta[0], self.agent[1] + delta[1])
            if not all(0 <= coordinate < 5 for coordinate in nxt):
                return "wall"
            if nxt in self.doors:
                required = f"{self.doors[nxt]}_key"
                if required not in self.keys:
                    return f"locked: needs {required}"
            self.agent = nxt
            return f"at {nxt}"

        if action == "pick":
            item = self.items.pop(self.agent, None)
            if item is None:
                return "nothing here"
            if item.endswith("_key"):
                self.keys.add(item)
            else:
                self.carrying = item
            return f"picked {item}"

        if action == "drop":
            if self.agent == self.goal_tile and self.carrying:
                self.carrying = None
                return "DELIVERED"
            return "cannot drop here"

        return "unknown action"

    def neighbors(self, position: tuple[int, int]) -> Iterable[tuple[int, int]]:
        x, y = position
        for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            nxt = (x + dx, y + dy)
            if 0 <= nxt[0] < 5 and 0 <= nxt[1] < 5:
                yield nxt

    def shortest_path(self, start: tuple[int, int], target: tuple[int, int]):
        from collections import deque

        queue = deque([start])
        parent = {start: None}
        while queue:
            position = queue.popleft()
            if position == target:
                break
            for nxt in self.neighbors(position):
                if nxt in parent:
                    continue
                if nxt in self.doors:
                    required = f"{self.doors[nxt]}_key"
                    if required not in self.keys:
                        continue
                parent[nxt] = position
                queue.append(nxt)
        if target not in parent:
            return None

        path = []
        position = target
        while position != start:
            previous = parent[position]
            if previous is None:
                return None
            px, py = previous
            x, y = position
            path.append(
                "right" if x > px else "left" if x < px else
                "down" if y > py else "up"
            )
            position = previous
        path.reverse()
        return path


TASKS = {
    1: World(
        seed=1,
        energy=30,
        agent=(0, 0),
        doors={(3, 3): "red"},
        items={(1, 4): "red_key", (4, 0): "parcel"},
        goal_tile=(4, 4),
        fault_after=5,
    ),
    2: World(
        seed=2,
        energy=30,
        agent=(0, 0),
        doors={(2, 2): "blue", (3, 3): "red"},
        items={(1, 1): "blue_key", (4, 1): "red_key", (0, 4): "parcel"},
        goal_tile=(4, 4),
        fault_after=4,
    ),
    3: World(
        seed=3,
        energy=28,
        agent=(0, 0),
        doors={(1, 1): "green", (2, 2): "red", (3, 3): "blue"},
        items={(4, 0): "green_key", (4, 2): "red_key", (0, 4): "blue_key",
               (2, 4): "parcel"},
        goal_tile=(4, 4),
        fault_after=3,
        changed_goal=(1, 3),
    ),
}


def make_world(seed: int) -> World:
    template = TASKS[seed]
    return World(
        seed=template.seed,
        energy=template.energy,
        agent=template.agent,
        keys=set(),
        doors=dict(template.doors),
        items=dict(template.items),
        goal_tile=template.goal_tile,
        step=0,
        fault_after=template.fault_after,
        carrying=None,
        changed_goal=template.changed_goal,
    )
