#!/usr/bin/env python3
"""
PlutoChat с шифрованием (задания 3.1 + 3.2).

Два ноутбука + два PlutoSDR: на каждом запускается этот скрипт с одинаковыми
--cipher и --key. По открытому радиоканалу уходит только шифротекст.
"""
from __future__ import annotations

import argparse
import os
import queue
import sys
import threading
import time

from pluto_path import setup_pluto_path

setup_pluto_path()

from crypto.protocol import CIPHERS, decrypt_message, encrypt_message  # noqa: E402
from receiver_module.operation_RX import operation_RX  # noqa: E402
from transmission_module.operation_TX import operation_TX  # noqa: E402
from pluto_radio import PatchedPluto, connect_pluto  # noqa: E402

MHZ = int(1e6)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="PlutoChat с шифрованием (хакатон)")
    p.add_argument("--uri", default=os.environ.get("PLUTO_URI"),
                   help="usb: | ip:192.168.2.1 | auto если не задано")
    p.add_argument("--ip", default=None, help="Устарело: --uri ip:АДРЕС")
    p.add_argument("--user", default=os.environ.get("PLUTO_USER", "team"),
                   help="Имя в чате")
    p.add_argument("--cipher", choices=CIPHERS, default=os.environ.get("PLUTO_CIPHER", "aes128"),
                   help="caesar | aes128")
    p.add_argument("--key", default=os.environ.get("PLUTO_KEY", ""),
                   help="Общий секретный ключ (обязателен)")
    p.add_argument("--tx-lo-mhz", type=int, default=int(os.environ.get("PLUTO_TX_LO_MHZ", "1000")))
    p.add_argument("--rx-lo-mhz", type=int, default=int(os.environ.get("PLUTO_RX_LO_MHZ", "900")))
    p.add_argument("--sample-rate-mhz", type=int, default=10)
    p.add_argument("--bandwidth-mhz", type=int, default=10)
    p.add_argument("--tx-gain", type=int, default=0)
    return p


def configure_radio(sdr: PatchedPluto, args: argparse.Namespace) -> PatchedPluto:
    sdr.tx_lo = args.tx_lo_mhz * MHZ
    sdr.rx_lo = args.rx_lo_mhz * MHZ
    sdr.sample_rate = args.sample_rate_mhz * MHZ
    sdr.rx_rf_bandwidth = args.bandwidth_mhz * MHZ
    sdr.tx_rf_bandwidth = args.bandwidth_mhz * MHZ
    sdr.tx_hardwaregain_chan0 = args.tx_gain
    sdr.gain_control_mode_chan0 = "slow_attack"
    sdr.rx_buffer_size = int(2**16)
    sdr._tx_length = int(2**18)
    sdr.tx_cyclic_buffer = True
    return sdr


def transmit_secure(message: str, sdr: PatchedPluto, cipher: str, key: str) -> None:
    wire = encrypt_message(message, cipher, key)  # type: ignore[arg-type]
    print(f"[TX cipher={cipher}, len={len(wire)}]")
    operation_TX(sdr, wire, False, False)


def input_and_transmit(
    input_q: queue.Queue,
    exit_event: threading.Event,
    sdr: PatchedPluto,
    cipher: str,
    key: str,
) -> None:
    while not exit_event.is_set():
        try:
            user_input = input_q.get(timeout=1)
        except queue.Empty:
            continue
        if user_input is None:
            continue
        if user_input.lower() == "q":
            exit_event.set()
            break
        transmit_secure(user_input, sdr, cipher, key)


def receive_loop(
    exit_event: threading.Event,
    sdr: PatchedPluto,
    cipher: str,
    key: str,
) -> None:
    while not exit_event.is_set():
        raw = operation_RX(sdr, False)
        if not raw:
            time.sleep(0.3)
            continue
        try:
            plain = decrypt_message(raw, cipher, key)  # type: ignore[arg-type]
            print(f"\n<<< {plain}\n> ", end="", flush=True)
        except Exception as exc:
            print(f"\n<<< [не расшифровано: {exc}] raw={raw[:60]}...\n> ", end="", flush=True)
        time.sleep(0.5)


def chat(sdr: PatchedPluto, cipher: str, key: str) -> None:
    input_q: queue.Queue = queue.Queue()
    exit_event = threading.Event()

    tx_thread = threading.Thread(
        target=input_and_transmit,
        args=(input_q, exit_event, sdr, cipher, key),
        daemon=True,
    )
    rx_thread = threading.Thread(
        target=receive_loop,
        args=(exit_event, sdr, cipher, key),
        daemon=True,
    )
    tx_thread.start()
    rx_thread.start()

    print("Чат запущен. Введите сообщение (q — выход).")
    print("> ", end="", flush=True)
    try:
        while not exit_event.is_set():
            line = input()
            input_q.put(line)
            if line.lower() == "q":
                break
            print("> ", end="", flush=True)
    except KeyboardInterrupt:
        exit_event.set()

    input_q.put("q")
    tx_thread.join(timeout=3)
    rx_thread.join(timeout=3)


def main() -> int:
    args = build_parser().parse_args()
    if not args.key:
        print("Ошибка: укажите --key или переменную PLUTO_KEY", file=sys.stderr)
        return 1

    uri = args.uri or (f"ip:{args.ip}" if args.ip else None)
    print(f"Pluto: {uri or 'auto'} | cipher: {args.cipher} | user: {args.user}")
    print("Подключение к PlutoSDR...")
    sdr = connect_pluto(uri, args.user)
    configure_radio(sdr, args)
    print(repr(sdr))
    chat(sdr, args.cipher, args.key)
    return 0


if __name__ == "__main__":
    sys.exit(main())
