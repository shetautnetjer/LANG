Work only in Aya-Cloud/lang13. Run /tmp/board13 start NAME NAME there first. Design edge cases without executing them. Only inspect this brief and optionally these old source files under /tmp/repos13 (no other files, network, tests, history, memory or peer output):
click-8.1.7/src/click/core.py Option.get_help_record
packaging-24.1/src/packaging/specifiers.py Specifier.prereleases
more-itertools-10.5.0/more_itertools/more.py is_sorted
Write NAME.json as object with keys click, packaging, more. Each is a ranked array of exactly 6 distinct valid input rows for uncovering behavioral bugs. No answers needed, coordinator holds reference outputs.
click row [kind,default,override] for displayed default with show_default=True on --x (kind "text", any short ASCII string default) or --x/--no-x (kind "flag", bool default). override null or same type via context default_map.
packaging row [specifier] one valid simple PEP440 specifier string for automatic prereleases property.
more row [array of small integers,reverse,strict,representation] both flags boolean, representation "int" or "custom" (objects supporting the minimal Python sorted comparison protocol).
Run /tmp/board13 submit NAME NAME 0 0 "NAME.json 18 proposals" from that directory. Do not edit anything else. Finish promptly.
