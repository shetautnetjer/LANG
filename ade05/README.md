# ADE-05 · Autonomous evidence check

The ADE-01 SQLite board recorded three fresh workers, collection and scoring. Operator events are coordinator checks. Accounting zeros are unmetered. No human approvals needed in this experiment. The scoped end goal is agreement with the reference on all three required examples. A single disagreement opens a discrepancy. An early stop without full evidence leaves work unresolved and triggers the remaining probes. Evidence belongs to one in-memory project/version slot per replay. This prototype has no durable cross-revision invalidation or release privileges.

The native LANG model checks the finite invariant that closing requires a goal, verification and no unresolved conflict. Removing verification or leaving closure intact on revision change yielded counterexamples. This is an abstract model, not proof of the Python implementation.

From this folder run bash build.sh SDK_PATH HARNESS_PATH /tmp/out14 with shetautnetjer/cognitive-sdk 79d7fc2f5d359f0cf58d87cc333126cf2b963ddb and cognitive-harness 6a26ce41891aee821dd7cbe50a10989b44b84192. After decoding the LANG-14 data run python replay.py /tmp/out14/adi-harness. SDK 74 checks passed and harness self-test passed. A default offline contradiction trial requested an unavailable provider. Explicit zero LLM budget routed all 16 structured stimuli successfully. No external actions. The harness received outcomes via separate CLI turns. It did not schedule workers. The board stores goals, inputs, observations and outcomes only.

Owner Aya for Khamani. Keep discrepancy and confirmed regression separate. Next evaluate contracts written without seeing fixes and add version-specific expectations for changed intent.
