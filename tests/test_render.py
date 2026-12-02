import pytest

pytest.importorskip("tkinter")  # the UI helpers import Tkinter

from ui.components.common import glass_crop, logo_image, make_background, render_round  # noqa: E402


def test_pillow_assets():
    bg = make_background(900, 600, "Aurora")
    assert bg.size == (900, 600)
    assert glass_crop(bg, (0, 0, 250, 600)).size == (250, 600)
    assert render_round(200, 80, 20, (26, 24, 64), border=(80, 76, 150), shadow=8, glow="#8b5cf6").size == (216, 96)
    assert logo_image(64).size == (64, 64)
