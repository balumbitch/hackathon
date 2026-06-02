#!/usr/bin/env python3
"""
Демо на ОДНОМ ноутбуке и ОДНОМ Pluto (задания 3.1–3.2).

Pluto в режиме digital loopback: TX сразу попадает в RX внутри чипа.

Примеры:
  python pluto_loopback_demo.py --uri usb:
  python pluto_loopback_demo.py --uri ip:192.168.2.1
  python pluto_loopback_demo.py          # auto: usb, затем IP
"""
from __future__ import annotations

import argparse
import os
import sys
import time

from pluto_path import setup_pluto_path

setup_pluto_path()

from crypto.protocol import decrypt_message, encrypt_message  # noqa: E402
from pluto_radio import connect_pluto  # noqa: E402
from receiver_module.operation_RX import operation_RX  # noqa: E402
from transmission_module.operation_TX import operation_TX  # noqa: E402

MHZ = int(1e6)


def main() -> int:
    p = argparse.ArgumentParser(description="Pluto loopback: один ноут, один Pluto")
    p.add_argument(
        "--uri",
        default=os.environ.get("PLUTO_URI"),
        help="usb: | ip:192.168.2.1 | ip:pluto.local (по умолчанию — auto)",
    )
    p.add_argument("--ip", default=None, help="Устарело: используйте --uri ip:...")
    p.add_argument("--cipher", default="aes128", choices=("aes128", "caesar"))
    p.add_argument("--key", default=os.environ.get("PLUTO_KEY", "demo-key"))
    p.add_argument("--freq-mhz", type=int, default=915, help="Одна частота TX=RX")
    p.add_argument("--message", default="Привет с одного Pluto!")
    args = p.parse_args()

    uri = args.uri
    if args.ip and not uri:
        uri = f"ip:{args.ip}"

    print("Поиск Pluto...")
    try:
        sdr = connect_pluto(uri, "loopback-demo")
    except ConnectionError as e:
        print(e, file=sys.stderr)
        print("\nЗапустите диагностику: python check_pluto.py", file=sys.stderr)
        return 1

    print(f"Подключено: {sdr._uri_used}, digital loopback...")
    sdr.loopback = 1
    sdr.tx_lo = args.freq_mhz * MHZ
    sdr.rx_lo = args.freq_mhz * MHZ
    sdr.sample_rate = 10 * MHZ
    sdr.rx_rf_bandwidth = 10 * MHZ
    sdr.tx_rf_bandwidth = 10 * MHZ
    sdr.tx_hardwaregain_chan0 = -10
    sdr.gain_control_mode_chan0 = "manual"
    sdr.rx_hardwaregain_chan0 = 30
    sdr.rx_buffer_size = int(2**16)
    sdr._tx_length = int(2**18)
    sdr.tx_cyclic_buffer = True

    plain = args.message
    wire = encrypt_message(plain, args.cipher, args.key)  # type: ignore[arg-type]
    print(f"Открытый текст: {plain}")
    print(f"В эфир (шифр):  {wire[:72]}...")

    print("Передача...")
    operation_TX(sdr, wire, plotGraphs=False, info=False)
    time.sleep(1.5)

    print("Приём...")
    for _ in range(15):
        raw = operation_RX(sdr, plot_graphs=False)
        if raw:
            print(f"Принято (wire): {raw[:72]}...")
            try:
                decoded = decrypt_message(raw, args.cipher, args.key)  # type: ignore[arg-type]
                print(f"Расшифровано:   {decoded}")
                if decoded.strip() == plain.strip():
                    print("\nOK: loopback + шифрование работают на одном Pluto.")
                    return 0
            except Exception as exc:
                print(f"Ошибка расшифровки: {exc}")
        time.sleep(0.5)

    print("\nНе удалось принять кадр. Попробуйте --freq-mhz 900 или меньше TX gain.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
