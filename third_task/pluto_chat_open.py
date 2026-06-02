#!/usr/bin/env python3
"""
Открытый чат без шифрования (задание 3.1) — обёртка над upstream pluto_chat_wo_setting.
"""
from __future__ import annotations

import argparse
import os
import sys

from pluto_path import setup_pluto_path

setup_pluto_path()

# Импорт после setup
import pluto_chat_wo_setting as open_chat  # noqa: E402

MHZ = int(1e6)


def main() -> int:
    p = argparse.ArgumentParser(description="PlutoChat открытый канал")
    p.add_argument("--uri", default=os.environ.get("PLUTO_URI"))
    p.add_argument("--ip", default=None)
    p.add_argument("--user", default="team")
    args = p.parse_args()

    from pluto_radio import connect_pluto

    uri = args.uri or (f"ip:{args.ip}" if args.ip else None)
    print(f"Открытый чат: Pluto {uri or 'auto'}, user={args.user}")

    open_chat.tx_lo_frequency = 1000 * MHZ
    open_chat.rx_lo_frequency = 900 * MHZ

    my_sdr = connect_pluto(uri, args.user)
    my_sdr.tx_lo = open_chat.tx_lo_frequency
    my_sdr.rx_lo = open_chat.rx_lo_frequency
    my_sdr.sample_rate = open_chat.sampling_rate
    my_sdr.rx_rf_bandwidth = open_chat.bandwidth
    my_sdr.tx_rf_bandwidth = open_chat.bandwidth
    my_sdr.tx_hardwaregain_chan0 = open_chat.tx_gain
    my_sdr.gain_control_mode_chan0 = open_chat.rx_gain_type
    my_sdr.rx_buffer_size = open_chat.rx_sample_size
    my_sdr._tx_length = open_chat.tx_sample_size

    print(repr(my_sdr))
    open_chat.chat(my_sdr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
