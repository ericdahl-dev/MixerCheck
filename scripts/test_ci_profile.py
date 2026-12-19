#!/usr/bin/env python3
"""Tests for ci_profile.py's pure parts: the ECDSA signature conversion the App Store Connect token needs.
Run: python3 scripts/test_ci_profile.py"""
import os, sys, unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ci_profile


def der(r: bytes, s: bytes) -> bytes:
    body = bytes([0x02, len(r)]) + r + bytes([0x02, len(s)]) + s
    return bytes([0x30, len(body)]) + body


class DerToRawTests(unittest.TestCase):
    def test_two_32_byte_integers(self):
        r, s = bytes(range(1, 33)), bytes(range(33, 65))
        self.assertEqual(ci_profile.der_to_raw(der(r, s)), r + s)

    def test_a_leading_zero_byte_is_dropped_and_a_short_integer_is_padded(self):
        r = b"\x00" + b"\x80" + bytes(31)   # 33 bytes: DER adds 0x00 when the top bit is set
        s = b"\x01\x02"                      # 2 bytes: a small value
        raw = ci_profile.der_to_raw(der(r, s))
        self.assertEqual(len(raw), 64)
        self.assertEqual(raw[:32], b"\x80" + bytes(31))
        self.assertEqual(raw[32:], bytes(30) + b"\x01\x02")

    def test_b64url_has_no_padding(self):
        self.assertEqual(ci_profile.b64url(b"\xff\xfe"), "__4")


if __name__ == "__main__":
    unittest.main(verbosity=1)
