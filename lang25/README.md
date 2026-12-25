# LANG-25 inventory replay

Run the revision workflow from the repository root with its pinned Ptah, SDK
and harness revisions. Build lang21 before lang25, then run
`python3 -O -m unittest -v lang25.test_inventory`. Linux only.

The driver takes a mode and scope. Each LANG-21 graph packet is followed by
five counted key/digest maps. Supply the trusted host pin, then capture and
reference snapshots for the first and second reads. The first epoch always
requires full evidence. Mode cold recomputes all claims, full reuses claims
with a full inventory, and delta reuses claims with a PTAH-37 change inventory.
Each output has native refresh nanoseconds and coverage followed by a ptah36
frame. Peak verifier RSS in KiB is written to stderr on normal exit.

This is a controlled test transport. The host preloads snapshots and the
fixture repeats synthetic evidence for deterministic tests. It has no live
authority authentication or release privileges. Production callers must
supply fresh independent views, durably pin the latest parent and verify
the table root independently. Never derive those pins from untrusted packets.
The default legacy client rejects the new frame format.
