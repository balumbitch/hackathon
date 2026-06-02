"""Тесты шифрования без SDR."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from crypto.protocol import decrypt_message, encrypt_message


def test_caesar_roundtrip():
    key = "hackathon"
    msg = "Hello Team 3!"
    wire = encrypt_message(msg, "caesar", key)
    assert wire.startswith("CAE1:")
    assert decrypt_message(wire, "caesar", key) == msg


def test_aes_roundtrip():
    key = "super-secret-key"
    msg = "Секретное сообщение 123"
    wire = encrypt_message(msg, "aes128", key)
    assert wire.startswith("AES1:")
    assert decrypt_message(wire, "aes128", key) == msg


def test_auto_detect_aes():
    wire = encrypt_message("test", "aes128", "k")
    assert decrypt_message(wire, None, "k") == "test"


if __name__ == "__main__":
    test_caesar_roundtrip()
    test_aes_roundtrip()
    test_auto_detect_aes()
    print("OK: all crypto tests passed")
