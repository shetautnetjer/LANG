# LANG research branch audit · 2026-12-24

Compared with edge 63dcb7e6. This is an ancestry and code inventory, without a rerun of historical experiments.
The earlier review/lang01-clean-merge tree matches the base. All other research tips are reachable from cog-06 (cb6497e), 38 commits ahead and two behind edge.

- ctx04-session-pilot and ctx05-drift cover context and change detection.
- lang02 through lang06 add state, graph, persistence and routing experiments. Inspect LANG-01/graph.hpp, state_model.hpp, states.cpp, incremental.cpp and persistent.cpp separately before any port.
- lang07 through lang10 cover SMT obligations, history and dependency discovery. Prioritize the lang09 unchanged-caller checks for future regression tests.
- ade01-board and ade02-workers include LANG-11. lang12 through lang17 pair with ADE-03 through ADE-08. Preserve observed dependencies alongside learned routing as described by lang17-ade08 (78f0396).
- sdk-evidence-01 and cog-01 through cog-06 contain downstream experiments. Review separately with their owning projects.

Keep prior branches intact. An aggregate merge would also import model artifacts, experiment logs and an older CPU workflow. LANG-18 extends the bounded compiler independently.
