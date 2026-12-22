Create 12 rows as JSON array. Each describes an optional new test of a different function. Fields:
- id: unique camelCase function name
- input: lowercase alternate mode string that selects an initially unvisited branch
- changed: lowercase resource stem, e.g. "schedules" (no extension)
- description: natural description of this function, 5-12 words
- body: ONE JS expression evaluated only in the alternate mode. The only allowed operations are string literals, + for concatenation, read("key") and lookup("label") which returns the result of read(registry[label]). Use single quotes in JS. No other syntax.
- registry: object mapping string labels to lowercase resource stems, can be empty.
A changed resource causes a bug only when the expression actually reads the changed resource. Include 5-7 positives and realistic negative lookalikes, with both direct and registry reads, one split string key, a constant, and a two-resource combination. No labels or expected results in the file. Runtime is built by another team. Only fictional examples.
