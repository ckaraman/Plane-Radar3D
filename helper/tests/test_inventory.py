"""Envanter E2: the Heybe marker, the fit to the card and the change test. Synthetic
pictures only: runs on Windows and Linux, without a card or a screen."""

import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from deck import inventory as inv  # noqa: E402

MAGENTA, CYAN, SIG_A, SIG_B = (255, 0, 255), (0, 255, 255), (255, 0, 0), (0, 255, 0)


def screen(w=400, h=200, bg=(20, 40, 60)):
    return Image.new("RGB", (w, h), bg)


def put_marker(img, x, y, sig=SIG_A, magenta=MAGENTA, cyan=CYAN):
    d = ImageDraw.Draw(img)
    d.rectangle((x, y, x + 3, y + 3), fill=magenta)
    d.rectangle((x + 4, y, x + 7, y + 3), fill=cyan)
    d.rectangle((x + 8, y, x + 11, y + 3), fill=sig)
    return img


# ------------------------------------------------------------------ find_marker

def test_find_marker():
    assert inv.find_marker(put_marker(screen(), 123, 77)) == (123, 77)


def test_find_marker_within_tolerance():
    img = put_marker(screen(), 10, 10, magenta=(230, 25, 240), cyan=(20, 235, 220))
    assert inv.find_marker(img) == (10, 10)


def test_find_marker_needs_both_colours():
    img = screen()
    ImageDraw.Draw(img).rectangle((50, 50, 53, 53), fill=MAGENTA)  # magenta alone
    ImageDraw.Draw(img).rectangle((80, 50, 87, 53), fill=MAGENTA)  # 8 wide magenta, no cyan
    assert inv.find_marker(img) is None


def test_find_marker_skips_lookalike_first():
    img = screen()
    ImageDraw.Draw(img).rectangle((5, 5, 8, 8), fill=MAGENTA)  # a pink thing on the screen
    put_marker(img, 200, 120)
    assert inv.find_marker(img) == (200, 120)


def test_find_marker_cut_at_edge():
    img = put_marker(screen(), 394, 50)  # cyan half off the picture
    assert inv.find_marker(img) is None


def test_find_marker_is_fast_on_a_wide_screen():
    import time
    img = put_marker(screen(3440, 1440), 3000, 1300)
    t = time.perf_counter()
    assert inv.find_marker(img) == (3000, 1300)
    assert time.perf_counter() - t < 1.0


# ------------------------------------------------------------------ read_marker

def test_read_marker():
    small = put_marker(screen(12, 4), 0, 0, sig=SIG_B)
    assert inv.same_sig(inv.read_marker(small), SIG_B)


def test_read_marker_none_without_marker():
    assert inv.read_marker(screen(12, 4)) is None
    assert inv.read_marker(None) is None


def test_same_sig():
    assert inv.same_sig((250, 5, 0), SIG_A)
    assert not inv.same_sig(SIG_A, SIG_B)


# ------------------------------------------------------------------ fit / differs

def test_fit_keeps_ratio_and_centres():
    out = inv.fit(Image.new("RGB", (400, 100), (200, 0, 0)))
    assert out.size == (inv.CARD_W, inv.CARD_H)
    assert out.getpixel((400, 212))[0] > 150  # picture in the middle
    assert out.getpixel((400, 5)) == (0, 0, 0)  # dark bands above and below


def test_differs():
    a = screen()
    assert not inv.differs(a, a.copy())
    b = a.copy()
    ImageDraw.Draw(b).text((100, 100), "7", fill=(255, 255, 255))  # a stack count changed
    assert inv.differs(a, b)
    assert inv.differs(a, screen(300, 200))  # other size


# ------------------------------------------------------------------ Watcher

class World:
    """A fake screen and clock for the Watcher."""

    def __init__(self):
        self.t = 100.0
        self.marker = True
        self.sig = SIG_A
        self.grid = screen(300, 80, (50, 50, 50))
        self.grabs = []
        self.settings = {"inv_on": True, "inv_rect": [500, 600, 300, 80], "inv_mark": [500, 590]}

    def grab(self, bbox):
        self.grabs.append(bbox)
        if bbox[2] - bbox[0] == 12:
            return put_marker(screen(12, 4), 0, 0, sig=self.sig) if self.marker else screen(12, 4)
        return self.grid.copy()

    def grid_grabs(self):
        return [b for b in self.grabs if b[2] - b[0] != 12]


def watcher(w):
    return inv.Watcher(w.grab, clock=lambda: w.t, settings=lambda: w.settings)


def run(w, x, secs):
    for _ in range(secs):
        x.tick()
        w.t += 1


def test_watcher_off_grabs_nothing():
    w = World()
    w.settings["inv_on"] = False
    x = watcher(w)
    run(w, x, 5)
    assert w.grabs == [] and x.state()["frame_id"] == 0


def test_watcher_without_region_grabs_nothing():
    w = World()
    w.settings["inv_rect"] = []
    x = watcher(w)
    run(w, x, 5)
    assert w.grabs == []


def test_watcher_first_frame():
    w = World()
    x = watcher(w)
    run(w, x, 3)
    st = x.state()
    assert st["frame_id"] == 1 and st["seen"] == 0
    assert st["jpeg"][:2] == b"\xff\xd8"
    assert w.grabs[0] == (500, 590, 512, 594)
    assert w.grid_grabs()[0] == (500, 600, 800, 680)


def test_watcher_reads_only_the_marker_while_nothing_changes():
    w = World()
    x = watcher(w)
    run(w, x, 3)
    n = len(w.grid_grabs())
    run(w, x, 30)
    assert len(w.grid_grabs()) == n


def test_watcher_grabs_on_sig_change():
    w = World()
    x = watcher(w)
    run(w, x, 5)
    ImageDraw.Draw(w.grid).rectangle((10, 10, 40, 40), fill=(200, 200, 0))
    w.sig = SIG_B
    run(w, x, 3)
    assert x.state()["frame_id"] == 2


def test_watcher_min_gap_between_frames():
    w = World()
    x = watcher(w)
    x.tick()
    w.t += 1
    x.tick()  # first frame here
    assert x.state()["frame_id"] == 1
    ImageDraw.Draw(w.grid).rectangle((10, 10, 40, 40), fill=(200, 200, 0))
    w.sig = SIG_B
    w.t += 1
    x.tick()
    w.t += 0.6
    x.tick()
    assert x.state()["frame_id"] == 1  # under 3 s: waits, keeps the wish
    w.t += 2
    x.tick()
    assert x.state()["frame_id"] == 2


def test_watcher_same_picture_is_not_a_new_frame():
    w = World()
    x = watcher(w)
    run(w, x, 5)
    w.sig = SIG_B  # e.g. an item picked up and put back
    run(w, x, 5)
    assert x.state()["frame_id"] == 1


def test_watcher_marker_gone_keeps_last_frame():
    w = World()
    x = watcher(w)
    run(w, x, 5)
    w.marker = False
    run(w, x, 10)
    st = x.state()
    assert st["frame_id"] == 1 and st["jpeg"] and st["seen"] >= 9


def test_watcher_grabs_again_when_marker_comes_back():
    w = World()
    x = watcher(w)
    run(w, x, 5)
    w.marker = False
    ImageDraw.Draw(w.grid).rectangle((10, 10, 40, 40), fill=(200, 200, 0))
    run(w, x, 5)
    w.marker = True
    run(w, x, 3)
    assert x.state()["frame_id"] == 2 and x.state()["seen"] == 0


def test_watcher_safety_grab():
    w = World()
    x = watcher(w)
    run(w, x, 5)
    n = len(w.grid_grabs())
    run(w, x, int(inv.Watcher.SAFETY) + 2)
    assert len(w.grid_grabs()) == n + 1


def test_watcher_new_region_starts_over():
    w = World()
    x = watcher(w)
    run(w, x, 5)
    w.settings = dict(w.settings, inv_rect=[0, 0, 300, 80])
    ImageDraw.Draw(w.grid).rectangle((10, 10, 40, 40), fill=(200, 200, 0))
    run(w, x, 4)
    assert x.state()["frame_id"] == 2
    assert w.grid_grabs()[-1] == (0, 0, 300, 80)


def test_watcher_grab_failure_is_quiet():
    w = World()
    x = inv.Watcher(lambda bbox: None, clock=lambda: w.t, settings=lambda: w.settings)
    run(w, x, 5)
    assert x.state()["frame_id"] == 0 and x.state()["seen"] is None


# ------------------------------------------------------------------ settings check

def test_clean_rect_and_mark():
    assert inv.clean_rect([1, 2, 300, 80]) == [1, 2, 300, 80]
    assert inv.clean_rect([1, 2, 10, 80]) == []  # too small
    assert inv.clean_rect([1, 2, "a", 80]) == []
    assert inv.clean_rect([-1900, 2, 300, 80]) == [-1900, 2, 300, 80]  # left screen
    assert inv.clean_mark([5, 6]) == [5, 6]
    assert inv.clean_mark([5]) == []
    assert inv.clean_mark([5, True]) == []


# ------------------------------------------------------------------ config

def test_config_keeps_inventory_settings(tmp_path):
    from deck.config import Config
    c = Config(str(tmp_path / "c.json"))
    assert c.settings["inv_on"] is False and c.settings["inv_rect"] == [] and c.settings["inv_mark"] == []
    c.set_settings({"inv_on": True, "inv_rect": [10, 20, 300, 80], "inv_mark": [10, 8]})
    d = Config(str(tmp_path / "c.json"))
    assert d.settings["inv_on"] is True
    assert d.settings["inv_rect"] == [10, 20, 300, 80] and d.settings["inv_mark"] == [10, 8]


def test_config_drops_bad_region(tmp_path):
    from deck.config import Config
    c = Config(str(tmp_path / "c.json"))
    c.set_settings({"inv_rect": [1, 2, "x", 4], "inv_mark": [1]})
    assert c.settings["inv_rect"] == [] and c.settings["inv_mark"] == []
