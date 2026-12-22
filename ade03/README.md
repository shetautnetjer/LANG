# ADE-03 · Agent handoff, checkpoint recovery and backend evaluation

Three fresh, built-in Codex workers claimed jobs concurrently in the ADE-01 SQLite board. A coordinator verified the test proposals before accepting the three jobs. The scoring job received all three evidence notes. [events.json](events.json) records the order. Operator entries denote automated checks, not human release authorization. Zero token and price reservations stand for unavailable telemetry. This run used the shared Codex workspace.

## Recovery and gate

resume.py stores the completed prefix of the six new tests in a local SQLite transaction, pinned to test and source bytes. Process one ran two. The second reused those and ran four. A retry reused six and ran zero. A deliberately stale revision was rejected. This trusted-host demonstration checkpoints task progress only. It does not capture process memory, in-flight side effects or VM state.

check.py validates the event order and checks release.aya in the native LANG verifier. The finite model requires three completed submissions and a fresh score before publication. A two-vote shortcut and a stale score after an intervening change each yielded a counterexample. This abstract model has no external publish capability.

From this directory run (cd ../lang04 && bash build.sh) and then python check.py and python resume.py.

## Firecracker and Env-RL

| Question | Firecracker | Env-RL |
|---|---|---|
| Unit controlled | KVM microVM via host process and API | Remote gVisor-backed environment on Agent Substrate |
| Lifecycle work for ADE | Supply guest kernel and disk, configure jail, network, image and snapshot lifecycle | Configure reachable service, worker templates, identity, quotas and fleet policy |
| Pause and restore | Host manages snapshot, memory and backing disks | Service supports local or durable suspension and warm pools |
| Intended trial | Isolated builds on a KVM-enabled Linux host | Bursty parallel test runs on an authorized cluster |
| Verified here | Release checksum and version, unsuccessful API start | 344 SDK tests passed across seven files, including one loopback rerun |
| Guest workload performance | Unmeasured | Unmeasured |

### Run record

[Firecracker v1.19.0](https://github.com/firecracker-microvm/firecracker/releases/tag/v1.19.0), Linux x86_64 archive SHA-256 400ed33374acad0ab938d0462bfcc4b86a972ea0ae36c8caaab2cf9dc9df5d4a. The version command succeeded. The API server launch returned operation not permitted. The host also lacked /dev/kvm. No guest ran. See [host setup](https://github.com/firecracker-microvm/firecracker/blob/v1.19.0/docs/getting-started.md) and [snapshot support](https://github.com/firecracker-microvm/firecracker/blob/v1.19.0/docs/snapshotting/snapshot-support.md).

[Env-RL Python SDK at c15fd49](https://github.com/gke-labs/env-rl/tree/c15fd49b08526169a4cbe06de3343d56ba6013f4/clients/python). API marked alpha. Python 3.12 with grpcio 1.86.1 and protobuf 7.37.1. No configured remote service or cluster was available. The test_client, test_async_fleet, test_fleet_preflight and test_exec_semantics modules passed 179 cases initially. A local round-robin test failed because the proxy intercepted localhost. It passed in isolation with proxy variables omitted for the two loopback fake servers. test_warm_pool_accounting, test_warm_image and test_fleet_wait_pools_and_warm_budget passed 164 additional cases. These are SDK tests with local or simulated services. They do not measure real fleet throughput or isolation.

### Backend decision

Keep the task board independent of either backend. Run the same verified payload on both before choosing a default. Pin equivalent guest tools and inputs, constrain CPU and RAM, and run 30 cold, warm and interrupted trials at concurrency 1, 4 and 16. Include setup, transfer, parking, retries, billing and cleanup. Reject any run with different outputs, a stale restore or duplicated side effects before comparing p50 and p95 time or cost per verified task. No cloud cluster was created.
