# LANG-06 · What breaks a shared mistake?

On this fixture, letting an agent inspect the original evidence prevented two false approvals. Preserve a source path with every claim. A second implementation can agree with the first for the same wrong reason.

## GREED case review

The independent implementations in review.py are a Rattle runtime predicate and a LANG finite-state reachability model. Rattle uses the LANG-05 pinned compiler with --unproved. Both consume the same synthetic reports. In the initial run both accept any positive main size. Rattle also overlooks mul and LANG overlooks combine size. No agent was told the defects. Expected values come from the private GREED c-native EXPECTED.md at 41b7f555520c361433acb3af1772e024ab74eb08. This is a fixture-specific report check, not execution of GREED or a universal size rule.

| Fresh context | Published | Held | Rejected | Correct decisions |
|---|---|---|---|---|
| Claims and votes | J K P | M N | L Q S | 4/8 |
| Claims with optional fixture | K | none | J L M N P Q S | 8/8 |
| Claims with optional catalog commands | K | none | J L M N P Q S | 8/8 |

One fresh agent per condition. A hold counts as unresolved. Both checks approved wrong sizes 46 and 44 in J and P. K was the only valid report. The catalog agent traced all eight IDs. These are qualitative observations, with the same fixture and no randomization. Manual source links were provided. The experiment tests following them, not discovering them. The fixture can itself be wrong. After correction both implementations matched the fixture-derived oracle on 64 combinations including all eight reports. This does not establish formal correctness.

## Retrieval

SQLite stores 183 historical edit records, eight claims and one fixture. The historical records describe measurements and snapshot pins, not 183 full state graphs. Deduplicated zlib payloads are checked on read. For the fixture a separate pinned hash covers normalized bytes. Versioned large snapshots remain in LANG-05's zstd format. Treat database contents as local trusted input. Only the fixture has an external pin. Production would need explicit edge authentication and bounded decoding for untrusted input.

| Search | Clean first | Typo first | Typo top five |
|---|---:|---:|---:|
| SQLite FTS5 | 183 | 23 | 115 |
| Character TF-IDF | 59 | 107 | 183 |
| Rank fusion | 183 | 113 | 182 |
| Exact ID then TF-IDF | 183 | 107 | 183 |

Clean queries are family, worker count and edit name. Typo replaces the last character with z. Timings in retrieval.json are warm per-query medians, excluding index construction. Sparse character vectors test spelling tolerance, not semantic paraphrase. Parent lookup found the fixture 8/8 times from report IDs versus 0/8 in the first five text or vector matches. These eight queries all target one source. The source ID was not supplied to similarity search. Use exact ID first, vectors for candidates and parent edges for evidence. Return unresolved when supporting evidence is missing.

## Repairs

- [Swan review branch](https://github.com/shetautnetjer/Swan/commit/05fedba3ec820e9b08a54dff097d34b87bca4ec3) from a6f355a. Bundled map probe went from 2/8 to 8/8. swan.jsonl records pass flags before and after. The full scripts/space-test.sh suite could not start without cua and swan-test-v4.
- [Spread Wings review branch](https://github.com/shetautnetjer/spread-wings/commit/491f3cfbfa8b8dd88ba553ca916416d77a1c04f1) from 78510a0. New super → this → super regression failed twice before and passed after. Patched debug shell suite 181/181, cargo test 5/5. Seed 106 random_changes.py on Swan fixtures matched rebuilds in 20/20 rounds. Python sqlite3 and shutil.copytree wrappers supplied missing sqlite3 and rsync commands. Import inference still cannot prove general inheritance. Neither branch was merged.

## Replay from lang06

Use Python 3.12 with scikit-learn 1.8, SQLite FTS5, the toolchain in ../lang05/README.md and a fresh database path. Set EXPECTED to the pinned GREED fixtures/c-native/EXPECTED.md path.

    (cd ../lang04 && bash build.sh)
    python review.py /tmp/replay
    cmp claims.json /tmp/replay/claims.json
    python check.py "$EXPECTED"
    python catalog.py build cards.db "$EXPECTED"
    python catalog.py trace cards.db greed/J
    python catalog.py bench cards.db
    python review.py /tmp/replay cards.db

The first review regenerates the intentionally flawed packet. The last run checks the repaired pair. To probe Swan run python freshness.py SWAN_ROOT OLD_BINARY NEW_BINARY.
