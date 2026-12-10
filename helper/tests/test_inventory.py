"""Envanter E2: the Heybe marker, the fit to the card and the change test. Synthetic
pictures only: runs on Windows and Linux, without a card or a screen."""

import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from deck import inventory as inv  # noqa: E402

MAGENTA, CYAN, SIG_A, SIG_B = (255, 0, 255), (0, 255, 255), (255, 0, 0), (0, 255, 0)


def find_marker(img):
    found = inv.locate(img)
    return found and found[0]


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
    assert find_marker(put_marker(screen(), 123, 77)) == (123, 77)


def test_find_marker_within_tolerance():
    img = put_marker(screen(), 10, 10, magenta=(230, 25, 240), cyan=(20, 235, 220))
    assert find_marker(img) == (10, 10)


def test_find_marker_needs_both_colours():
    img = screen()
    ImageDraw.Draw(img).rectangle((50, 50, 53, 53), fill=MAGENTA)  # magenta alone
    ImageDraw.Draw(img).rectangle((80, 50, 87, 53), fill=MAGENTA)  # 8 wide magenta, no cyan
    assert find_marker(img) is None


def test_find_marker_skips_lookalike_first():
    img = screen()
    ImageDraw.Draw(img).rectangle((5, 5, 8, 8), fill=MAGENTA)  # a pink thing on the screen
    put_marker(img, 200, 120)
    assert find_marker(img) == (200, 120)


def test_find_marker_cut_at_edge():
    img = put_marker(screen(), 394, 50)  # cyan half off the picture
    assert find_marker(img) is None


def test_find_marker_is_fast_on_a_wide_screen():
    import time
    img = put_marker(screen(3440, 1440), 3000, 1300)
    t = time.perf_counter()
    assert find_marker(img) == (3000, 1300)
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


# ------------------------------------------------------------------ Sender (E3)

class FakeWatcher:
    def __init__(self):
        self.st = {"seen": None, "frame_id": 0, "jpeg": None, "w": 800, "h": 424}

    def state(self):
        return dict(self.st)

    def frame(self, n, seen=0):
        self.st.update(frame_id=n, jpeg=b"\xff\xd8pic%d" % n, seen=seen)


class FakeDev:
    def __init__(self, invv=True):
        self.hello = {"invv": 1} if invv else {}
        self.connected = True
        self.sent, self.states = [], []
        self.fail = False

    def send_inv(self, jpeg, w, h, abort=lambda: False):
        if self.fail or abort():
            return False
        self.sent.append(jpeg)
        return True

    def send_inv_state(self, seen):
        self.states.append(seen)
        return True


def sender(w, t):
    return inv.Sender(w, clock=lambda: t[0])


def test_sender_sends_a_new_frame_once():
    w, d, t = FakeWatcher(), FakeDev(), [100.0]
    s = sender(w, t)
    s.pump(d)
    assert d.sent == []
    w.frame(1)
    s.pump(d)
    s.pump(d)
    assert d.sent == [b"\xff\xd8pic1"]
    w.frame(2)
    s.pump(d)
    assert len(d.sent) == 2


def test_sender_needs_invv():
    w, d, t = FakeWatcher(), FakeDev(invv=False), [100.0]
    w.frame(1)
    sender(w, t).pump(d)
    assert d.sent == [] and d.states == []


def test_sender_waits_for_the_cover():
    w, d, t = FakeWatcher(), FakeDev(), [100.0]
    s = sender(w, t)
    w.frame(1)
    s.pump(d, cover_waiting=lambda: True)
    assert d.sent == []
    s.pump(d, cover_waiting=lambda: False)
    assert len(d.sent) == 1


def test_sender_retries_after_a_failed_send():
    w, d, t = FakeWatcher(), FakeDev(), [100.0]
    s = sender(w, t)
    w.frame(1)
    d.fail = True
    s.pump(d)
    d.fail = False
    s.pump(d)
    assert len(d.sent) == 1


def test_sender_state_on_change_and_every_30_s():
    w, d, t = FakeWatcher(), FakeDev(), [100.0]
    s = sender(w, t)
    w.frame(1, seen=0)
    s.pump(d)
    assert d.states == [0]
    t[0] += 10
    s.pump(d)
    assert d.states == [0]  # nothing new
    w.st["seen"] = 4  # the bag went big
    s.pump(d)
    assert d.states == [0, 4]
    t[0] += 31
    w.st["seen"] = 35
    s.pump(d)
    assert d.states == [0, 4, 35]


def test_sender_reset_sends_again():
    w, d, t = FakeWatcher(), FakeDev(), [100.0]
    s = sender(w, t)
    w.frame(1)
    s.pump(d)
    s.reset()  # the card came back (it may have restarted)
    s.pump(d)
    assert len(d.sent) == 2 and len(d.states) == 2


# ------------------------------------------------------------------ the bag moved (1.15.1)

def put_end(img, x, y, w1=6, w2=6):
    """Heybe's bottom right marker: cyan, then magenta."""
    d = ImageDraw.Draw(img)
    d.rectangle((x, y, x + w1 - 1, y + 5), fill=CYAN)
    d.rectangle((x + w1, y, x + w1 + w2 - 1, y + 5), fill=MAGENTA)
    return img


def test_locate_both_corners():
    img = put_end(put_marker(screen(), 50, 40), 300, 150)
    assert inv.locate(img) == ((50, 40), (300, 150))


def test_locate_without_end_marker():
    assert inv.locate(put_marker(screen(), 50, 40)) == ((50, 40), None)  # an older Heybe
    assert inv.locate(put_end(screen(), 300, 150)) is None


def test_locate_end_squares_a_pixel_off():
    for w1, w2 in ((5, 6), (7, 6), (6, 5), (6, 7)):
        mark, end = inv.locate(put_end(put_marker(screen(), 50, 40), 300, 150, w1, w2))
        assert mark == (50, 40) and abs(end[0] - 300) <= 1 and end[1] == 150, (w1, w2)


def test_locate_end_is_below_and_right_of_the_marker():
    img = put_end(put_marker(screen(), 100, 100), 20, 10)
    assert inv.locate(put_end(img, 300, 150)) == ((100, 100), (300, 150))


def test_move_rect():
    r = [60, 70, 300, 80]
    assert inv.move_rect(r, [50, 40], [400, 200], (50, 40), (400, 200)) == r
    assert inv.move_rect(r, [50, 40], [400, 200], (50, 10), (400, 200)) == [60, 40, 300, 110]  # two rows more
    assert inv.move_rect(r, [50, 40], [], (55, 42), (400, 200)) == [65, 72, 300, 80]  # old region: moved only
    assert inv.move_rect(r, [50, 40], [400, 200], (50, 40), None) is None  # corner covered: size unknown
    assert inv.move_rect(r, [50, 40], [400, 200], (50, 135), (400, 200)) is None  # nothing left


class MovingWorld(World):
    """The marker is only where the bag is; find() is the full-screen search."""

    def __init__(self):
        super().__init__()
        self.at, self.end, self.finds, self.front = (500, 590), (790, 700), 0, True
        self.settings["inv_end"] = [790, 700]

    def grab(self, bbox):
        self.grabs.append(bbox)
        if bbox[2] - bbox[0] == 12:
            here = self.marker and bbox[:2] == self.at
            return put_marker(screen(12, 4), 0, 0, sig=self.sig) if here else screen(12, 4)
        return screen(bbox[2] - bbox[0], bbox[3] - bbox[1], (50, 50, 50))

    def find(self):
        if not self.front:
            return None
        self.finds += 1
        return (self.at, self.end) if self.marker else None


def mover(w):
    return inv.Watcher(w.grab, clock=lambda: w.t, settings=lambda: w.settings, find=w.find)


def test_watcher_follows_the_bag_to_another_character():
    w = MovingWorld()
    x = mover(w)
    run(w, x, 5)
    assert w.finds == 0 and x.state()["frame_id"] == 1
    w.at = (500, 560)  # a bag one row taller
    run(w, x, 7)
    assert w.grid_grabs()[-1] == (500, 570, 800, 680)
    assert x.state()["frame_id"] == 2 and x.state()["seen"] == 0
    n = w.finds
    run(w, x, 20)
    assert w.finds == n  # found: back to the 12x4 pixels


def test_watcher_searches_seldom_while_the_bag_is_away():
    w = MovingWorld()
    x = mover(w)
    run(w, x, 5)
    w.marker = False  # big or closed
    run(w, x, 30)
    assert 5 <= w.finds <= 7


def test_watcher_search_waits_for_the_game():
    w = MovingWorld()
    x = mover(w)
    run(w, x, 5)
    w.at, w.front = (500, 560), False
    run(w, x, 10)
    assert x.state()["seen"] >= 9
    w.front = True
    run(w, x, 6)
    assert x.state()["seen"] == 0


def test_watcher_ignores_a_bag_without_its_corner():
    w = MovingWorld()
    x = mover(w)
    run(w, x, 5)
    w.at, w.end = (500, 560), None  # a tooltip over the corner
    run(w, x, 10)
    assert x.state()["frame_id"] == 1
    w.end = (790, 700)
    run(w, x, 8)
    assert x.state()["frame_id"] == 2


def test_config_keeps_the_end_marker(tmp_path):
    from deck.config import Config
    c = Config(str(tmp_path / "c.json"))
    assert c.settings["inv_end"] == []
    c.set_settings({"inv_end": [790, 700]})
    assert Config(str(tmp_path / "c.json")).settings["inv_end"] == [790, 700]
    c.set_settings({"inv_end": [1]})
    assert c.settings["inv_end"] == []
