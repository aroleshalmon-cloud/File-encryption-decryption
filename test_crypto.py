import os
import unittest

import crypto_engine as ce


class CryptoEngineTests(unittest.TestCase):
    def test_round_trip_text(self):
        data = b"Confidential: semester results"
        blob = ce.encrypt_bytes(data, "correct horse battery")
        self.assertNotIn(b"Confidential", blob)
        self.assertEqual(ce.decrypt_bytes(blob, "correct horse battery"), data)

    def test_round_trip_binary(self):
        data = os.urandom(300_000)
        blob = ce.encrypt_bytes(data, "pa$$w0rd-long")
        self.assertEqual(ce.decrypt_bytes(blob, "pa$$w0rd-long"), data)

    def test_unicode_password(self):
        blob = ce.encrypt_bytes(b"hello", "pässwörd-日本語")
        self.assertEqual(ce.decrypt_bytes(blob, "pässwörd-日本語"), b"hello")

    def test_wrong_password_fails(self):
        blob = ce.encrypt_bytes(b"secret", "right-password")
        with self.assertRaises(ce.DecryptionError):
            ce.decrypt_bytes(blob, "wrong-password")

    def test_tampered_ciphertext_fails(self):
        blob = bytearray(ce.encrypt_bytes(b"secret data", "right-password"))
        blob[-1] ^= 1
        with self.assertRaises(ce.DecryptionError):
            ce.decrypt_bytes(bytes(blob), "right-password")

    def test_tampered_header_fails(self):
        blob = bytearray(ce.encrypt_bytes(b"secret data", "right-password"))
        blob[10] ^= 1   # inside the salt
        with self.assertRaises(ce.DecryptionError):
            ce.decrypt_bytes(bytes(blob), "right-password")

    def test_not_our_file(self):
        with self.assertRaises(ce.InvalidFileError):
            ce.decrypt_bytes(b"just a plain text file, not encrypted at all", "x")

    def test_truncated_file(self):
        blob = ce.encrypt_bytes(b"secret", "right-password")
        with self.assertRaises(ce.InvalidFileError):
            ce.decrypt_bytes(blob[:20], "right-password")

    def test_unique_salt_and_nonce(self):
        a = ce.encrypt_bytes(b"same", "same-password")
        b = ce.encrypt_bytes(b"same", "same-password")
        self.assertNotEqual(a, b)

    def test_empty_password_rejected(self):
        with self.assertRaises(ValueError):
            ce.encrypt_bytes(b"x", "")

    def test_large_file_round_trip(self):
        data = os.urandom(8 * 1024 * 1024)
        blob = ce.encrypt_bytes(data, "right-password")
        self.assertEqual(ce.decrypt_bytes(blob, "right-password"), data)

    def test_empty_file_round_trip(self):
        blob = ce.encrypt_bytes(b"", "right-password")
        self.assertEqual(ce.decrypt_bytes(blob, "right-password"), b"")


if __name__ == "__main__":
    unittest.main(verbosity=2)
