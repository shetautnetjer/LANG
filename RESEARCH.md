# LANG, crystals and ADE · Research map

Start with [the replay kernel](LANG-01/README.md). A crystal is a stored claim with supporting evidence, scope and revision. Reuse requires knowing what could invalidate it. A digest can detect an edit after capture but cannot establish that the original claim was true.

| Question | Read | Inspect |
|---|---|---|
| What is stored, compressed or reopened? | [CRYSTAL-01 through 05](CTX-03.md) | [Crystal experiments](ctx03/crystals.py) |
| What changes during incremental verification? | [Transition crystals](lang03/README.md) | [Persistent verification](lang04/README.md) |
| What if sources disagree or disappear? | [Conflicts, retrieval and Z3](lang07/README.md) | [Unchanged dependents](lang09/README.md) |
| When is another check worthwhile? | [History replay](lang08/README.md) and [stop errors](lang13/README.md) | [Coverage and learned routing](lang14/README.md) |
| Can agents derive tests from intent? | [Blind bounded goals](lang15/README.md) | [Temporal requirements](lang16/README.md) |
| How does work continue after a restart? | [Harness dispatch](ade06/README.md) | [Persistent evidence checks](ade07/README.md) |

These are research prototypes on a review branch. Each report states what ran, assumptions and limitations. A bounded check covers only the declared domain.

## Discovering dependencies

[LANG-17](lang17/README.md) compares six independent agents, observed reads and Boros on reopening decisions. [ADE-08](ade08/README.md) shows why the record of a claim's dependencies must change when execution takes a new path.

## Cognitive harness

[COG-01](cog01/README.md) adds a C++ work planner, compares an optional Boros ranker with simple rules, and replays the candidate’s own checks after a restart.

[COG-02](cog02/README.md) compares two SDK repairs on independent cases and tests cross-revision reuse in a fresh workflow and a real SDK rebuild. A stale-input control shows why the caller must verify dependency manifests.

[COG-03](cog03/README.md) discovers hidden input dependencies, tests Boros against observed reads and replays the specialist in C++ and PyTorch on CPU.

[COG-04](cog04/README.md) trains and retires advisory Boros models on real SDK builds. [Research notes](cog04/STUDY.md) test ideas from NablaPO, PDE-JEPA, NeDO, Soma and ReJEPA, including a separate numerical check against an iteration budget.

[COG-05](cog05/README.md) tests whether early repair work pays off. It includes five fresh agents, two CPU Boros policies, live LANG checks, matched dependency counterexamples, a capacity study and a [NeuralSplice review](cog05/NEURALSPLICE.md).
