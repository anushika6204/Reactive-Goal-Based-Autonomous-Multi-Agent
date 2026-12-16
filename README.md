# Topic 7 Agent Architectures

This project implements and benchmarks four required agent architectures plus a
utility-based stretch agent in a shared 5x5 grid world.

## Setup

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
```

Set `OPENAI_API_KEY` only if live planning and role responses are wanted. The
project runs without a key using deterministic local fallbacks, so no secret is
needed for assessment execution.

```powershell
$env:OPENAI_API_KEY="..."
python compare.py
python -m pytest -q
```

## Run individual agents

```powershell
python -c "from env import make_world; from a1_reactive import reactive; print(reactive(make_world(1)))"
python -c "from env import make_world; from a2_goal import fallback_plan,execute; w=make_world(2); p=fallback_plan(w); w=make_world(2); print(execute(w,p))"
python -c "from env import make_world; from a3_autonomous import autonomous; print(autonomous(make_world(3)))"
python -c "from env import make_world; from a4_multi import team_run; print(team_run(make_world(2)))"
python -c "from env import make_world; from a5_utility import utility_run; print(utility_run(make_world(3)))"
```

## Architecture summary

- **Reactive:** Reads only the latest percept and applies condition-action rules.
  It has no plan or historical memory.
- **Goal-based:** Builds a complete ordered plan before execution and records
  the first deviation or blocking action.
- **Autonomous:** Combines planning, failure diagnosis, and bounded replanning
  with a maximum of three revisions.
- **Multi-agent:** Uses separate Scout, Planner, and Actor roles and an explicit
  message bus.
- **Utility:** Scores progress, energy cost, and locked-door risk before acting.

## Environment

Three `make_world(seed)` task seeds vary doors, keys, parcel position, energy,
and fault timing. Seed 3 also changes the goal after step 3, providing a visible
changed-goal fault. Tool faults occur probabilistically after `fault_after`.
Every benchmark run is deterministic because it uses seed-derived random
number generation.

## Hand optimal step counts

The following are hand-calculated optimal action counts, including one `pick`
for each key and parcel and one `drop` at delivery:

- Seed 1: **18 actions** — acquire red key, acquire parcel, enter door, deliver.
- Seed 2: **22 actions** — acquire blue key and red key, acquire parcel, and
  deliver to `(4, 4)`.
- Seed 3: **25 actions** — acquire green, red, and blue keys, acquire parcel,
  and deliver.

## Output

`python compare.py` prints the success, mean-step, cost, and recovery table and
writes one structured trace for each seed under `traces/`.

## Selection guide

Use a reactive agent for fully observable, low-cost, rule-complete tasks where
the next percept is sufficient and replanning would be wasteful. Use a
goal-based planner when state is predictable, the task is short, and token cost
or latency matters more than recovery. Use an autonomous agent when faults,
changed goals, or partial observations are common and a small number of
replans is affordable. Use a team only when specialist roles, explicit audit
messages, or independent tool ownership provide real value; otherwise it
multiplies cost and coordination failures. A utility agent is defensible for
energy-scarce tasks with competing goals, especially when candidate actions
can be scored with a known, inexpensive function.

## Reflection

The main lesson from this assessment is that architectural sophistication is not
a reliability guarantee. The environment is shared, seeded, and deterministic,
yet it deliberately injects tool faults and a changed goal. The reactive agent
is cheap and fast, but its lack of history makes doors and deferred key
collection structurally difficult. The goal-based agent performs well while the
world matches its initial state, but a stale plan fails when the environment
changes. The autonomous design spends more and takes more revisions, but
refreshing its plan from the current state gives it a defensible recovery
mechanism. The multi-agent implementation exposes the communication cost:
each role has an explicit channel, yet extra rounds and model calls can consume
budget without adding progress.

The utility variant adds an explicit tradeoff between progress, energy, and
risk. It is useful where a goal-based plan may spend the wrong amount of
energy. The strongest selection decision is therefore driven by observability,
fault rate, and budget rather than reputation. Fully known, static tasks favor
simple planning or rules; uncertain, changing tasks favor critic and replanning;
high-cost or low-budget tasks favor fewer model calls. Honest traces, failure
logs, and the measured comparison table are more useful than anecdotes.
