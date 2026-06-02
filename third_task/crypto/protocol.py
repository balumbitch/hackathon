"""
Шифрование для PlutoChat (задание 3.2).

Поддерживаемые алгоритмы:
  - caesar  — шифр Цезаря (базовый уровень)
  - aes128  — AES-128-CBC + PKCS7 (максимум баллов за сложность)
"""
from __future__ import annotations

import base64
import hashlib
import os
import re
from typing import Literal

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

CipherName = Literal["caesar", "aes128"]
CIPHERS: tuple[str, ...] = ("caesar", "aes128")

_PREFIX_AES = "AES1:"
_PREFIX_CAESAR = "CAE1:"


def _caesar_shift(key: str) -> int:
    if not key:
        return 3
    if key.isdigit():
        return int(key) % 26
    return sum(ord(c) for c in key) % 26


def _caesar_encrypt(text: str, shift: int) -> str:
    out = []
    for ch in text:
        if "a" <= ch <= "z":
            out.append(chr((ord(ch) - ord("a") + shift) % 26 + ord("a")))
        elif "A" <= ch <= "Z":
            out.append(chr((ord(ch) - ord("A") + shift) % 26 + ord("A")))
        else:
            out.append(ch)
    return "".join(out)


def _caesar_decrypt(text: str, shift: int) -> str:
    return _caesar_encrypt(text, (26 - shift) % 26)


def _aes_key(key: str) -> bytes:
    return hashlib.sha256(key.encode("utf-8")).digest()[:16]


def _aes_encrypt(plaintext: str, key: str) -> str:
    iv = os.urandom(16)
    padder = padding.PKCS7(128).padder()
    padded = padder.update(plaintext.encode("utf-8")) + padder.finalize()
    cipher = Cipher(algorithms.AES(_aes_key(key)), modes.CBC(iv))
    encryptor = cipher.encryptor()
    ct = encryptor.update(padded) + encryptor.finalize()
    blob = base64.urlsafe_b64encode(iv + ct).decode("ascii")
    return f"{_PREFIX_AES}{blob}"


def _aes_decrypt(payload: str, key: str) -> str:
    raw = base64.urlsafe_b64decode(payload.encode("ascii"))
    iv, ct = raw[:16], raw[16:]
    cipher = Cipher(algorithms.AES(_aes_key(key)), modes.CBC(iv))
    decryptor = cipher.decryptor()
    padded = decryptor.update(ct) + decryptor.finalize()
    unpadder = padding.PKCS7(128).unpadder()
    return (unpadder.update(padded) + unpadder.finalize()).decode("utf-8")


def encrypt_message(plaintext: str, cipher: CipherName, key: str) -> str:
    """Возвращает строку, безопасную для передачи через frame_generator (ASCII)."""
    cipher = cipher.lower()  # type: ignore[assignment]
    if cipher == "caesar":
        shift = _caesar_shift(key)
        body = _caesar_encrypt(plaintext, shift)
        return f"{_PREFIX_CAESAR}{shift:02d}:{body}"
    if cipher == "aes128":
        return _aes_encrypt(plaintext, key)
    raise ValueError(f"Unknown cipher: {cipher}. Use: {CIPHERS}")


def decrypt_message(wire: str, cipher: CipherName | None, key: str) -> str:
    """Расшифровка; cipher=None — автоопределение по префиксу."""
    wire = wire.strip()
    if cipher is None:
        if wire.startswith(_PREFIX_AES):
            cipher = "aes128"
        elif wire.startswith(_PREFIX_CAESAR):
            cipher = "caesar"
        else:
            raise ValueError("Cannot detect cipher; set --cipher explicitly")

    cipher = cipher.lower()  # type: ignore[assignment]

    if cipher == "aes128":
        if not wire.startswith(_PREFIX_AES):
            raise ValueError("Expected AES1: prefix")
        return _aes_decrypt(wire[len(_PREFIX_AES):], key)

    if cipher == "caesar":
        if not wire.startswith(_PREFIX_CAESAR):
            raise ValueError("Expected CAE1: prefix")
        m = re.match(r"^CAE1:(\d{2}):(.+)$", wire, re.DOTALL)
        if not m:
            raise ValueError("Invalid CAE1 wire format")
        shift = int(m.group(1))
        return _caesar_decrypt(m.group(2), shift)

    raise ValueError(f"Unknown cipher: {cipher}")


def looks_encrypted(text: str) -> bool:
    return text.startswith(_PREFIX_AES) or text.startswith(_PREFIX_CAESAR)
