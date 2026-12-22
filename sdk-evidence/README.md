# SDK evidence 01 · Keep learned candidates separate from observed links

The cognitive SDK Bellman solver counted unknown edge kinds as observed. A negative test using inferred failed against the original library. The [C++ patch](sdk.patch) filters unknown strings even when predictions are enabled, rejects non-string fields during JSON parsing and retains the documented observed default for an omitted kind. This preserves legacy behavior, so producers still need to label their predictions explicitly. The SDK passed 78 checks and the rebuilt offline harness self-test passed. This branch contains a review patch. No changes were pushed to the source repositories.

## Reproduce

Use a clean copy of shetautnetjer/cognitive-sdk 79d7fc2f5d359f0cf58d87cc333126cf2b963ddb and cognitive-harness 6a26ce41891aee821dd7cbe50a10989b44b84192. Set SDK and HARNESS to their absolute paths. Run from sdk-evidence.

```sh
git -C "$SDK" apply "$PWD/sdk.patch"
out=$(mktemp -d)
bash ../ade05/build.sh "$SDK" "$HARNESS" "$out"
g++ -std=c++20 -I"$SDK/include" "$SDK/src/adi_cog_cli.cpp" "$out/sdk.a" -o "$out/adi-cog"
python replay.py "$out/adi-cog" "$out/adi-harness" ../lang10/observations.json
```

The new LANG-10 collection matched the stored observations byte for byte. The native solver tests one-step reachability from outputs to files using separate actions per file. Observed means recorded by a tool, with no claim that every inventory link is a true call. The offline harness received the three observed inventories and routed each to PREMISE_CHECK. Python orchestrates the CLI calls and compares selections to actual fixture outcomes. The types fix and the policy comparison are separate experiments. The patch does not explain the improvement over static calls.

| Evidence | Pairs checked | Missed of 36 affected |
|---|---:|---:|
| Swan and Spread Wings explicit calls | 8 | 28 |
| Add compiler inventory | 32 | 16 |
| Add observed runtime reads | 48 | 0 |
| Also include stored Boros top candidate | 54 | 0 |
| Complete fallback when reads are unavailable | 120 | 0 |

Three small TypeScript fixtures. These are selection counts, not timings or production accuracy. No GREED execution. The next comparison should feed independent GREED fixture expectations into the same evidence interface. Evaluate ranking by time until the first verified difference under a fixed budget. Keep missing observations unresolved until verified.
