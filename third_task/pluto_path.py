"""Добавляет upstream pluto-chat в sys.path."""
import sys
from pathlib import Path

UPSTREAM = Path(__file__).resolve().parent / "pluto-chat-upstream"


def setup_pluto_path(*, patch_radio: bool = True) -> Path:
    root = str(UPSTREAM)
    if root not in sys.path:
        sys.path.insert(0, root)
    if not UPSTREAM.is_dir():
        raise FileNotFoundError(
            f"Нет pluto-chat-upstream в {UPSTREAM.parent}. "
            "Выполните: git clone https://github.com/ounguder/pluto-chat.git pluto-chat-upstream"
        )
    if patch_radio:
        from pluto_radio import patch_upstream_my_radio

        patch_upstream_my_radio()
    return UPSTREAM
