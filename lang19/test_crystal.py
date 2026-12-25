"""Public, deterministic arithmetic, dependency and native contract checks."""

import json
import os
import unittest
from copy import deepcopy
from itertools import combinations

from lang18.audit import controls, pack

from .compute import SCHEMA, compute, solve, unique
from .crystal import reopen, replay, scope
from .followup import guarded
from .router import corpus, index
from .vectors import vector


def inputs(rule="weighted", i=0):
    args, unit, expected = vector(rule, i)
    call = dict(rule=rule, args=args, unit=unit, version=1)
    ref = scope("fixture", rule + "/" + str(i), 1, dict(call, value=expected))
    return call, ref


class Arithmetic(unittest.TestCase):
    def test_vectors(self):
        for rule in SCHEMA:
            for i in range(12):
                call, reference = inputs(rule, i)
                self.assertEqual(compute(call), reference["claim"])

    def test_invalid(self):
        for rule, args in [
            ("weighted", dict(values=["1"], weights=["0"])),
            ("weighted", dict(values=["1"], weights=["1", "2"])),
            ("weighted", dict(values=["2"], weights=["-1"])),
            ("weighted", dict(values=["1"] * 33, weights=["1"] * 33)),
            ("expectation", dict(values=["1"], probabilities=["1/2"])),
            ("posterior", dict(prior="0", sensitivity="1", false_positive="0")),
            ("posterior", dict(prior="2", sensitivity="0", false_positive="1")),
            ("evc", dict(improved="1", current="0", cost="-2")),
            ("feasible", dict(costs=["2"], utilities=["1"], budget="1")),
            ("feasible", dict(costs=["1", "1"], utilities=["2", "2"], budget="1")),
            ("defer", {}),
        ]:
            with self.subTest(rule=rule, args=args), self.assertRaises(ValueError):
                solve(rule, args)
        call, _ = inputs()
        for change in (dict(version=True), dict(unit="other"), dict(args={}), dict(extra=1)):
            with self.assertRaises(ValueError):
                compute(dict(call, **change))
        for bad in (1, 0.25, True, "2/4", "1/0", "1e20", "1" * 17, "-0"):
            with self.assertRaises(ValueError):
                solve("evc", dict(improved=bad, current="0", cost="1"))
        with self.assertRaises(ValueError):
            json.loads('{"rule":"x","rule":"y"}', object_pairs_hook=unique)

    def test_no_unsupported_or_tied_hybrid(self):
        lookup = index(corpus())
        pick = dict(boros="weighted", nearest="weighted", cues="weighted",
                    scores=[1, 0, 0, 0, 0, 0])
        for q in ("", "8472", "xyzzy"):
            self.assertEqual(guarded(q, pick, lookup), "defer")
        pick["scores"][1] = 1
        self.assertEqual(guarded("pool grades", pick, lookup), "defer")


class Invalidation(unittest.TestCase):
    def test_path(self):
        edges = {("arg", "rule"), ("rule", "answer")}
        data = dict(arg="a", rule="r", answer="v", other="x")
        self.assertFalse(reopen(data, dict(data, other="y"), edges, edges, "answer"))
        self.assertTrue(reopen(data, data, edges, edges, "answer", advisory=True))
        self.assertTrue(reopen(data, data, edges, set(), "answer"))
        self.assertTrue(reopen(data, data, set(), edges, "answer"))
        cycle = edges | {("answer", "arg")}
        self.assertTrue(reopen(data, data, cycle, cycle, "answer"))
        self.assertTrue(reopen(data, dict(data, arg=None), edges, edges, "answer"))
        missing = dict(data)
        del missing["arg"]
        self.assertTrue(reopen(missing, missing, edges, edges, "answer"))
        self.assertTrue(reopen(dict(missing, arg=None), missing, edges, edges, "answer"))

    def test_full_rebuild(self):
        # Independently hash the complete nested inputs before and after edits.
        # In a four-node DAG all 64 x 64 graph pairs are tractable.
        nodes = "abcd"
        links = list(combinations(nodes, 2))
        graphs = [{e for i, e in enumerate(links) if mask & (1 << i)}
                  for mask in range(64)]
        base = dict(zip(nodes, nodes))

        def full(graph, data):
            hashes = {}
            for k in nodes:
                hashes[k] = pack([data[k], [(s, hashes[s]) for s in nodes if (s, k) in graph]])
            return hashes["d"]

        for changed in ("a", "b", "c", "d", "unrelated"):
            edit = dict(base, **{changed: "v2"})
            before = [full(g, base) for g in graphs]
            after = [full(g, edit) for g in graphs]
            for i, old in enumerate(graphs):
                for j, new in enumerate(graphs):
                    self.assertEqual(reopen(base, edit, old, new, "d"), before[i] != after[j])


@unittest.skipUnless(os.environ.get("PTAH"), "native Ptah required for receipt checks")
class Evidence(unittest.TestCase):
    def withheld(self, result, ids, reason="counterexample"):
        self.assertEqual(result["verdict"], "deferred")
        self.assertFalse(result["receipt"])
        self.assertIsNone(result["value"])
        self.assertCountEqual([b["id"] for b in result["blockers"]], ids)
        self.assertEqual({b["reason"] for b in result["blockers"]}, {reason})

    def test_native(self):
        self.assertEqual(len(controls()), 5)
        receipts = set()
        for rule in SCHEMA:
            for i in range(12):
                call, ref = inputs(rule, i)
                proposal = scope("fixture", rule + "/" + str(i), 1, compute(call))
                report = replay(proposal, ref, pack(ref))
                self.assertEqual(report["verdict"], "verified")
                self.assertFalse(report["blockers"])
                receipts.add(report["receipt"])
        self.assertEqual(len(receipts), 60)

    def test_collisions(self):
        _, ref = inputs()
        pin = pack(ref)
        for change in (dict(revision=2), dict(source="other"), dict(question=pack("new"))):
            modified = dict(ref, **change)
            self.withheld(replay(modified, ref, pin), ["__equal:decision:bound"])
            self.withheld(replay(modified, modified, pin), ["__contract.decision.original"])
        _, evc = inputs("evc", 5)
        self.assertEqual(evc["claim"]["value"], "0")
        same_number = dict(evc, claim=compute(dict(
            rule="expectation", args={"values": ["0"], "probabilities": ["1"]},
            version=1, unit="utility")))
        self.withheld(replay(same_number, evc, pack(evc)),
                      ["same", "__equal:decision:matched", "__equal:decision:bound"])
        different = deepcopy(evc)
        different["claim"]["args"].update(improved="1", current="1")
        self.withheld(replay(different, evc, pack(evc)), ["__equal:decision:bound"])
        forged = deepcopy(ref)
        forged["claim"]["value"] = "999"
        for invalid, anchor in ((forged, pin), (ref, None), (ref, "bad pin")):
            with self.assertRaises(ValueError):
                replay(invalid, ref, anchor)
        self.withheld(replay(ref, ref, pin, action=True), ["__contract.decision.inert"])
        for old, advisory in ((dict(ref, revision=2), False), (ref, True)):
            self.withheld(replay(ref, ref, pin, old=old, advisory=advisory),
                          ["__obs.decision", "__equal:decision:matched",
                           "__contract.decision.source"], "missing_evidence")
        self.assertTrue(replay(ref, ref, pin, old=ref)["receipt"])
        with self.assertRaises(ValueError):
            replay(ref, ref, pin, advisory=True)


if __name__ == "__main__":
    unittest.main()
