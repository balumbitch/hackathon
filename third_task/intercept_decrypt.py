#!/usr/bin/env python3
"""
Перехват и расшифровка (задание 3.3).

Третий участник / вторая команда с Pluto в promiscuous-приёме слушает эфир
и расшифровывает, если известны cipher и key соперника.

Запуск:
  python intercept_decrypt.py --ip 192.168.2.1 --cipher aes128 --key their_secret
"""
from __future__ import annotations

import argparse
import os
import sys
import time

from pluto_path import setup_pluto_path

setup_pluto_path()

from crypto.protocol import CIPHERS, decrypt_message, looks_encrypted  # noqa: E402
from receiver_module.operation_RX import operation_RX  # noqa: E402
from pluto_radio import connect_pluto  # noqa: E402

MHZ = int(1e6)


def main() -> int:
    p = argparse.ArgumentParser(description="Перехват PlutoChat + расшифровка")
    p.add_argument("--uri", default=os.environ.get("PLUTO_URI"))
    p.add_argument("--ip", default=None)
    p.add_argument("--cipher", choices=[*CIPHERS, "auto"], default="auto")
    p.add_argument("--key", required=True, help="Ключ противника")
    p.add_argument("--rx-lo-mhz", type=int, default=int(os.environ.get("PLUTO_RX_LO_MHZ", "900")))
    p.add_argument("--sample-rate-mhz", type=int, default=10)
    p.add_argument("--bandwidth-mhz", type=int, default=10)
    p.add_argument("--log", default="logs/intercept.log")
    args = p.parse_args()

    os.makedirs(os.path.dirname(args.log) or ".", exist_ok=True)

    uri = args.uri or (f"ip:{args.ip}" if args.ip else None)
    sdr = connect_pluto(uri, "sniffer")
    sdr.rx_lo = args.rx_lo_mhz * MHZ
    sdr.sample_rate = args.sample_rate_mhz * MHZ
    sdr.rx_rf_bandwidth = args.bandwidth_mhz * MHZ
    sdr.tx_rf_bandwidth = args.bandwidth_mhz * MHZ
    sdr.gain_control_mode_chan0 = "slow_attack"
    sdr.rx_buffer_size = int(2**16)

    print(f"Сниффер на {sdr._uri_used}, RX LO={args.rx_lo_mhz} MHz. Ctrl+C — стоп.")
    cipher_arg = None if args.cipher == "auto" else args.cipher

    try:
        with open(args.log, "a", encoding="utf-8") as logf:
            while True:
                raw = operation_RX(sdr, False)
                if not raw:
                    time.sleep(0.3)
                    continue
                ts = time.strftime("%H:%M:%S")
                logf.write(f"[{ts}] RAW: {raw}\n")
                logf.flush()
                if not looks_encrypted(raw):
                    print(f"[{ts}] открытый текст: {raw}")
                    continue
                try:
                    plain = decrypt_message(raw, cipher_arg, args.key)  # type: ignore[arg-type]
                    print(f"[{ts}] *** ВЗЛОМ: {plain}")
                    logf.write(f"[{ts}] DECRYPTED: {plain}\n")
                except Exception as exc:
                    print(f"[{ts}] шифротекст (ошибка: {exc}): {raw[:80]}...")
    except KeyboardInterrupt:
        print("\nОстановлено.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
