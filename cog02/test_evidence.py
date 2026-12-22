import copy
import unittest

from evidence import validate_inputs, StaleManifest
from transfer import make_board


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.before = make_board("before", 165)
        self.after = make_board("after", 375)
        self.board = make_board("after", 375, copy.deepcopy(self.before))

    def test_order_does_not_matter(self):
        self.board["jobs"].reverse()
        for row in self.board["jobs"]:
            row["needs"].reverse()
        validate_inputs(self.board, self.after, self.before)

    def test_missing_change_or_dependency_blocks(self):
        for version in ("current", "previous"):
            for change in ("rate", "job", "edge", "stamp", "duplicate"):
                with self.subTest(version=version, change=change):
                    board = copy.deepcopy(self.board)
                    rows = (board if version == "current" else board["previous"])["jobs"]
                    if change == "rate":
                        rows[7]["stamp"] = "stale"
                    elif change == "job":
                        rows.pop()
                    elif change == "edge":
                        rows[-1]["needs"] = []
                    elif change == "stamp":
                        del rows[0]["stamp"]
                    elif change == "duplicate":
                        rows.append(rows[0])
                    with self.assertRaises(StaleManifest):
                        validate_inputs(board, self.after, self.before)


if __name__ == "__main__":
    unittest.main()
