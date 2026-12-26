"""AES-256-GCM file encryption with a password-derived key (PBKDF2-HMAC-SHA256).

Encrypted file layout (all bytes, no text encoding):

    MAGIC (5) | iterations (4, big-endian) | salt (16) | nonce (12) | ciphertext + GCM tag

The whole header is passed to AES-GCM as "associated data", so changing any
header byte, or any ciphertext byte, makes decryption fail the integrity check.
"""
import os
import struct

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

MAGIC = b"FENC1"
SALT_SIZE = 16
NONCE_SIZE = 12          # 96-bit nonce, the recommended size for GCM
KEY_SIZE = 32            # 32 bytes = 256-bit key
ITERATIONS = 600_000     # OWASP 2023 guidance for PBKDF2-HMAC-SHA256
MIN_ITERATIONS = 100_000
MAX_ITERATIONS = 5_000_000   # refuse absurd values from a tampered header
HEADER_SIZE = len(MAGIC) + 4 + SALT_SIZE + NONCE_SIZE
TAG_SIZE = 16


class CryptoError(Exception):
    """Base class for all errors raised by this module."""


class InvalidFileError(CryptoError):
    """The file is not something this tool encrypted (or is truncated)."""


class DecryptionError(CryptoError):
    """Wrong password, or the file was modified after encryption."""


def derive_key(password: str, salt: bytes, iterations: int = ITERATIONS) -> bytes:
    """Turn a password into a 256-bit key using PBKDF2-HMAC-SHA256."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=KEY_SIZE,
        salt=salt,
        iterations=iterations,
    )
    return kdf.derive(password.encode("utf-8"))


def encrypt_bytes(data: bytes, password: str) -> bytes:
    if not password:
        raise ValueError("Password must not be empty.")
    salt = os.urandom(SALT_SIZE)      # new random salt for every file
    nonce = os.urandom(NONCE_SIZE)    # new random nonce for every file
    header = MAGIC + struct.pack(">I", ITERATIONS) + salt + nonce
    key = derive_key(password, salt, ITERATIONS)
    ciphertext = AESGCM(key).encrypt(nonce, data, header)
    return header + ciphertext


def decrypt_bytes(blob: bytes, password: str) -> bytes:
    if len(blob) < HEADER_SIZE + TAG_SIZE or not blob.startswith(MAGIC):
        raise InvalidFileError("This file was not encrypted with this tool.")

    pos = len(MAGIC)
    (iterations,) = struct.unpack(">I", blob[pos:pos + 4])
    pos += 4
    salt = blob[pos:pos + SALT_SIZE]
    pos += SALT_SIZE
    nonce = blob[pos:pos + NONCE_SIZE]
    header = blob[:HEADER_SIZE]
    ciphertext = blob[HEADER_SIZE:]

    if not MIN_ITERATIONS <= iterations <= MAX_ITERATIONS:
        raise InvalidFileError("The file header is damaged.")

    key = derive_key(password, salt, iterations)
    try:
        return AESGCM(key).decrypt(nonce, ciphertext, header)
    except InvalidTag:
        # Wrong password and tampered data look identical on purpose.
        raise DecryptionError(
            "Decryption failed. The password is wrong or the file was changed."
        ) from None
