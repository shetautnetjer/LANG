"""Host framing is independent of the proof-enabled predicate."""
import unittest
from unittest.mock import patch
from .probe import gate


class GateFraming(unittest.TestCase):
    def test_incomplete_input_never_executes(self):
        with patch("lang23.probe.subprocess.check_output") as check:
            for n in (1,2,3,5,7):
                with self.assertRaises(ValueError):
                    gate("unused",b"\x01"*n)
            check.assert_not_called()

    def test_complete_rows_and_exact_output(self):
        with patch("lang23.probe.subprocess.check_output",return_value=b"1\n0\n") as check:
            self.assertEqual(gate("fixture",b"\x01"*8),b"1\n0\n")
            check.assert_called_once_with(["fixture"],input=b"\x01"*8,timeout=10)
        for bad in (b"1\n",b"1\n0\n0\n",b"1\n2\n",b"1\r0\n",b"1 0\n"):
            with patch("lang23.probe.subprocess.check_output",return_value=bad),self.assertRaises(ValueError):
                gate("fixture",b"\x01"*8)


if __name__=="__main__":
    unittest.main()
