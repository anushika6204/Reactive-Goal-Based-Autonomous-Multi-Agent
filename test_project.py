import json

from a1_reactive import reactive
from a2_goal import fallback_plan, execute
from a3_autonomous import autonomous
from a4_multi import team_run
from a5_utility import utility_run
from compare import benchmark
from env import make_world


def test_environment_supports_keys_doors_and_delivery():
    world = make_world(1)
    assert world.look().startswith("agent=")
    world.act("move", "down")
    world.act("move", "down")
    world.act("move", "down")
    world.act("move", "down")
    world.act("move", "right")
    assert world.act("pick").startswith("picked")


def test_goal_plan_can_be_executed():
    world = make_world(1)
    generated = fallback_plan(world)
    world = make_world(1)
    result = execute(world, generated)
    assert result["ok"]


def test_autonomous_produces_history():
    result = autonomous(make_world(3))
    assert "history" in result
    assert result["revisions"] <= 3


def test_multi_agent_uses_explicit_messages():
    result = team_run(make_world(1))
    assert "messages" in result
    assert all(set(message) == {"from", "to", "content"} for message in result["messages"])


def test_benchmark_shape():
    table = benchmark(runs_per_seed=2)
    assert set(table) == {"seed_1", "seed_2", "seed_3"}
    for seed in table.values():
        assert set(seed) == {"Reactive", "Goal-based", "Autonomous", "Multi-agent", "Utility"}
