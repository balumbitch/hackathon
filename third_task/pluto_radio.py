"""
Подключение к Pluto: USB, IP, auto.
Исправляет upstream MyRadio, который всегда подставляет ip:...
"""
from __future__ import annotations

import adi

DEFAULT_TRY_URIS = (
    "usb:",
    "ip:pluto.local",
    "ip:192.168.2.1",
    "ip:192.168.3.1",
)


def normalize_pluto_uri(uri_or_ip: str) -> str:
    u = uri_or_ip.strip()
    if not u:
        raise ValueError("Пустой URI Pluto")
    if u.startswith(("ip:", "usb:", "serial:")):
        return u
    if u.startswith("usb"):
        return u if u.startswith("usb:") else f"usb:{u}"
    return f"ip:{u}"


def scan_pluto_uris() -> list[str]:
    """Список URI из libiio (если установлен)."""
    found: list[str] = []
    try:
        import iio
    except ImportError:
        return found
    try:
        contexts = iio.scan_contexts()
    except Exception:
        return found
    for ctx in contexts:
        if isinstance(ctx, str):
            found.append(ctx)
        else:
            # pylibiio >= 0.25: ContextInfo objects
            uri = getattr(ctx, "uri", None) or str(ctx)
            desc = getattr(ctx, "description", "") or ""
            if "pluto" in uri.lower() or "pluto" in desc.lower() or "ad9361" in desc.lower():
                found.append(uri)
    return found


def try_connect(uri: str, user_name: str = "user") -> adi.Pluto | None:
    uri = normalize_pluto_uri(uri)
    try:
        sdr = PatchedPluto(uri, user_name)
        _ = sdr.sample_rate  # probe
        return sdr
    except Exception:
        return None


def connect_pluto(
    uri: str | None = None,
    user_name: str = "user",
    *,
    verbose: bool = True,
) -> PatchedPluto:
    """
    Подключение к Pluto.
    uri=None — перебор usb: и типичных IP.
    """
    candidates: list[str] = []
    if uri:
        candidates.append(normalize_pluto_uri(uri))
    else:
        candidates.extend(scan_pluto_uris())
        candidates.extend(DEFAULT_TRY_URIS)

    seen: set[str] = set()
    errors: list[str] = []
    for u in candidates:
        if u in seen:
            continue
        seen.add(u)
        if verbose:
            print(f"  пробую {u} ...", end=" ", flush=True)
        sdr = try_connect(u, user_name)
        if sdr is not None:
            if verbose:
                print("OK")
            return sdr
        if verbose:
            print("нет")
        errors.append(u)

    msg = (
        "Pluto не найден. Проверьте:\n"
        "  1) USB-кабель и питание (светодиод на Pluto)\n"
        "  2) brew install libiio   (драйвер IIO на Mac)\n"
        "  3) ping 192.168.2.1  или откройте PlutoSDR в браузере\n"
        "  4) Укажите URI вручную: --uri usb:  или --uri ip:192.168.2.1\n"
        f"Пробовали: {', '.join(errors[:8])}"
    )
    raise ConnectionError(msg)


class PatchedPluto(adi.Pluto):
    """Совместим с upstream MyRadio (operation_TX/RX)."""

    def __init__(
        self,
        uri_or_ip: str,
        user_name: str,
        tx_length: int = int(2**18),
        ongoing_transmission: bool = False,
    ):
        self._uri_used = normalize_pluto_uri(uri_or_ip)
        super().__init__(self._uri_used)
        self._user_name = user_name
        self._tx_length = tx_length
        self._ongoing_transmission = ongoing_transmission

    @property
    def user_name(self):
        return self._user_name

    def transmit_samples(self, samples):
        if self.tx_cyclic_buffer and self._ongoing_transmission:
            self.kill_tranmission()
        self.tx_cyclic_buffer = True
        tx_samples = samples * (2**14)
        self.tx(tx_samples)
        self._ongoing_transmission = True

    def kill_tranmission(self):
        self.tx_destroy_buffer()
        self._ongoing_transmission = False

    def receive_samples(self):
        for _ in range(5):
            samples = self.rx()
        return samples / (2**11)


def patch_upstream_my_radio() -> None:
    """Подменяет utils.my_radio.MyRadio на PatchedPluto."""
    import utils.my_radio as mr

    mr.MyRadio = PatchedPluto  # type: ignore[misc, assignment]
