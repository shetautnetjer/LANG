# LANG-16 · When history changes the answer

Three fresh workers received only the [goal](goal.md) and a focus. They proposed requirements, ambiguities and 18 examples with expected results. They agreed that read misses should leave the cache unchanged. This assumption needs to be explicit in any implementation. All three noted that key operations alone cannot express dependency changes. [ADE-07](../ade07/README.md) tests that separately.

The 14 unique examples caught all four seeded faults together. Reed missed one, failing to refresh the key on a repeated write. Rain and Clay each caught four. Agreement is checked against a last-use timestamp oracle. No majority vote is needed. The worker contexts shared a filesystem with instruction-only isolation.

For BA|C, writing B then A puts B first in line for eviction. Restoring keys alphabetically instead would evict A when C arrives. Both snapshots contain the same keys. A correct snapshot must retain recency too.

| Controlled fault | Distinct agent examples exposing it | Failing bounded histories |
|---|---:|---:|
| Restore alphabetically | 3 | 666 |
| Drop all keys on restart | 9 | 18,237 |
| Ignore successful reads | 3 | 450 |
| Ignore repeat writes | 2 | 450 |

The correct adapter agreed on all 35,424 histories with three to five operations and one internal restart. Longer agent histories were sampled only. These experiments use cachetools 5.3.3 and its private order field with a JSON round trip into a new cache. The faults are in test adapters. No upstream fixes or historical answers were consulted. No new Boros model was fitted.

Run bash check.sh from this directory with cachetools 5.3.3 installed and the LANG-04 verifier built. Results include the expected counterexample from a deliberately broken rule.
