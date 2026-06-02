#!/usr/bin/env python3
"""Проверка, видит ли Mac PlutoSDR."""
from __future__ import annotations

import subprocess
import sys


def main() -> int:
    print("=== Проверка PlutoSDR ===\n")

    print("1) ping 192.168.2.1")
    r = subprocess.run(
        ["ping", "-c", "2", "-W", "1000", "192.168.2.1"],
        capture_output=True,
        text=True,
    )
    print("   OK" if r.returncode == 0 else "   нет ответа (нормально, если только USB)")

    print("\n2) iio_info -s (нужен: brew install libiio)")
    try:
        out = subprocess.run(["iio_info", "-s"], capture_output=True, text=True, timeout=5)
        if out.returncode == 0:
            print(out.stdout or "(пусто)")
        else:
            print("   iio_info не найден или ошибка — установите libiio")
    except FileNotFoundError:
        print("   команда iio_info не установлена → brew install libiio")

    print("\n3) pylibiio scan")
    try:
        import iio

        ctxs = iio.scan_contexts()
        if not ctxs:
            print("   контекстов IIO не найдено")
        for c in ctxs:
            print(f"   {c}")
    except ImportError:
        print("   pip install pylibiio  (или идёт с pyadi-iio)")

    print("\n4) подключение через pyadi (auto)")
    try:
        from pluto_radio import connect_pluto

        sdr = connect_pluto(None, "probe", verbose=True)
        print(f"\n   Успех: {sdr._uri_used}")
        print(f"   sample_rate = {sdr.sample_rate}")
        return 0
    except ConnectionError as e:
        print(f"\n   {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
