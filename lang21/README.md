# LANG-21 / PTAH-33 · Recheck only the work that changed

A resident Ptah session owns verified file receipts for a single scope.
LANG reads two committed Git trees, extracts a local include graph and
compares full replay with incremental verification. The SDK receives an
ordered change frame and checks its scope, epoch, parent and complete
table digest against a host pin. The harness reopens affected work. Ptah
and SDK run in separate processes because their native symbols overlap.

## Results on four held-out repositories

The fixture author selected seven adjacent Git revisions per project before
opening the results. Each project contributed four shared-header changes,
two source changes and one unrelated change. The sample intentionally
emphasizes fan-out. No project was built or run. Holdout here means
withheld from implementation until the extractor, verifier and evaluation
protocol were frozen. Prior training exposure is unknown.

| Repository | File decisions | Affected | Missed if only direct files checked | Full µs | Incremental µs |
| --- | ---: | ---: | ---: | ---: | ---: |
| [libqalculate](https://github.com/Qalculate/libqalculate) | 489 | 199 | 175 | 888 | 767 |
| [ccache](https://github.com/ccache/ccache) | 1,624 | 138 | 119 | 3,335 | 1,863 |
| [cmus](https://github.com/cmus/cmus) | 1,183 | 234 | 227 | 2,013 | 1,564 |
| [labwc](https://github.com/labwc/labwc) | 1,442 | 272 | 246 | 2,397 | 1,997 |
| All 28 pairs | 4,738 | 843 | 767 | 2,211 | 1,604 |

- All 28 incremental table roots matched a cold start. Full and incremental
  frames and coverage receipts matched across ten alternating snapshots
  per pair. Reopened IDs and SDK/harness results matched independent full
  per-file forward traversal on all 4,738 file decisions. No false reopens
  or missing reopens on that graph. Checking only changed files found 76
  of 843. These are structural dependencies, not confirmed software bugs.
- On an AMD Ryzen 9 9950X3D, incremental verification won 28 of 28 paired
  comparisons. The table uses the median of each pair's five forward
  refresh medians. The reduction in the overall median was 27.46%.
  The ratio of the sums of pair medians was 1.423. This measures C++
  refresh with inventory checks and delta construction. Excludes Git I/O,
  extraction, trusted fixture generation, startup, wire transfer, SDK,
  scheduling and tokenization. Each pair used fresh processes per mode.
- Replacing 28 complete second snapshots with changes reduced o200k_base
  receipt payloads from 236,479 to 44,502 tokens (81.18%). Both paths
  also needed 236,376 initial tokens. Including initialization gives
  472,855 vs 280,878 (40.60%). These are transport tokens. No claim
  about total model context, GPU costs or authoring tokens.
- The receiver still checks a full state digest and the producer scans all
  provided records. State lasts for the life of a process. Restart requires
  a new trusted baseline. No automatic daemon or write permission.

## Limits and negative controls

The comparison uses exactly the same extracted graph for all algorithms.
Literal includes resolve relative to the source or by suffix. Ambiguous
matches include all candidates. Across the second snapshots, 21,022
directives resolved, none were ambiguous and 16,217 were unresolved
(15,986 angle-bracket and 231 quoted). This is a text scan with no
preprocessing, compiler search paths, macro expansion, generated files
or dynamic dependency tracking. Include counts repeat across revisions.
Do not use this incomplete extractor to certify a build. Before production
use, supply a trusted complete dependency manifest or defer missing inputs.

The fixture models two inventory authorities on one host from the same
captured graph. Per-file observation revisions are fixed at one in the
benchmark. Content digests, edges and snapshot epoch determine changes.
The independent full run pins the SDK root. This checks consistency only.
Test cases exercise missing records, stale frames, tampering, wrong scope,
changed roots, cycles, deletion, membership changes and ambiguous includes.
No external action or verification of arbitrary repository behavior follows.

## Run the public tests

Use the three revisions in [the CI workflow](../.github/workflows/revision.yml).
Set PTAH_PREFIX and SDK_PREFIX to the absolute install prefixes, HARNESS to
the matching source tree and OUT to an existing private build directory.
With C++20 and Python 3.11 or later, from the LANG root run

```sh
bash lang21/build.sh
python3 -O -m unittest -v lang21.test_revision lang21.test_stream_framing lang21.test_capture_recovery
```

The public smoke suite uses synthetic data. The original Git capture and
traces remain outside the repository. To run a fresh experiment, prepare a
directory containing local Git repositories and a set.json array. Each
entry has a repo label, dir relative to the directory, before and after
full lowercase hexadecimal IDs of adjacent commits. Use 40 digits for
SHA-1 repositories and 64 for SHA-256. Tree IDs and abbreviations are
rejected. Install tiktoken (measured with 0.14.0).
Freeze the manifest digest before testing and use a new result path.

```sh
python3 -m lang21.compare "$CORPUS" "$OUT" "$PIN" "$RESULT"
```

The oracle follows outgoing reads until the first changed record. It
resolves cycles together in dependency order, so readers can share a
completed result. Tests compare this traversal with full forward closure.
The reference shares input extraction and leaf validation with the system
under test. Next compare compiler depfiles against this approximation and
measure end-to-end cost under larger and less header-heavy histories.
