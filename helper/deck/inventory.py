"""Envanter (stage E2): the WoW bag on the card.

The Heybe add-on keeps a small bag open in game and draws a marker at its top left: three
4x4 squares, magenta, cyan and a "sig" square whose colour moves on whenever the bag changes.
Once a second the Watcher copies only those 12x4 pixels; it grabs the item grid (the region
the user picked) only when the sig colour changed, the marker came back, or a minute passed.
Every new picture is fitted to the card's 800x424 area as a baseline JPEG.

The Deck's Envanter page shows it (E2); the Sender takes it to the card (E3), after the
album cover, when the card says "invv"."""

import contextlib
import io
import threading
import time

from PIL import Image, ImageChops, ImageStat

CARD_W, CARD_H = 800, 424   # the card's picture area (below the page switcher)
SQ = 4                      # marker square, screen pixels
MARK_W, MARK_H = 3 * SQ, SQ
TOL = 40                    # colour tolerance; measured drift in game: 0
DIFF_LEVEL = 24             # a pixel counts as changed above this, per channel
JPEG_QUALITY = 80


# ------------------------------------------------------------------ pure parts

def _mask(img, lo, hi):
    """'L' mask, 255 where every channel is within lo..hi (per channel)."""
    bands = img.split()
    out = None
    for band, a, b in zip(bands, lo, hi):
        m = band.point(lambda v, a=a, b=b: 255 if a <= v <= b else 0)
        out = m if out is None else ImageChops.darker(out, m)
    return out


def _masks(img, tol):
    img = img.convert("RGB")
    magenta = _mask(img, (255 - tol, 0, 255 - tol), (255, tol, 255))
    cyan = _mask(img, (0, 255 - tol, 255 - tol), (tol, 255, 255))
    return magenta.tobytes(), cyan.tobytes()


def find_marker(img, tol=TOL):
    """Top left of the Heybe marker (magenta square, cyan square right of it) or None.
    Scans the whole picture: for 'Bölgeyi seç', not for the once-a-second loop."""
    w, h = img.size
    mag, cyan = _masks(img, tol)
    run = b"\xff" * SQ
    i = mag.find(run)
    while i >= 0:
        y, x = divmod(i, w)
        if x + 2 * SQ <= w and y + SQ <= h:
            ok = True
            for r in range(SQ):
                row = (y + r) * w
                if mag[row + x:row + x + SQ] != run or cyan[row + x + SQ:row + x + 2 * SQ] != run:
                    ok = False
                    break
            if ok:
                return (x, y)
        i = mag.find(run, i + 1)
    return None


def _mean(img, x):
    m = ImageStat.Stat(img.crop((x + 1, 1, x + SQ - 1, SQ - 1))).mean
    return tuple(int(round(v)) for v in m[:3])


def same_sig(a, b, tol=TOL):
    return a is not None and b is not None and all(abs(p - q) <= tol for p, q in zip(a, b))


def read_marker(small, tol=TOL):
    """The sig colour from a 12x4 grab at the saved marker point, or None if no marker."""
    if small is None or small.size[0] < MARK_W or small.size[1] < MARK_H:
        return None
    small = small.convert("RGB")
    if not same_sig(_mean(small, 0), (255, 0, 255), tol) or not same_sig(_mean(small, SQ), (0, 255, 255), tol):
        return None
    return _mean(small, 2 * SQ)


def fit(img, w=CARD_W, h=CARD_H):
    """The picture as large as fits w x h, centred on black."""
    img = img.convert("RGB")
    s = min(w / img.width, h / img.height)
    size = (max(1, round(img.width * s)), max(1, round(img.height * s)))
    out = Image.new("RGB", (w, h), (0, 0, 0))
    out.paste(img.resize(size, Image.LANCZOS), ((w - size[0]) // 2, (h - size[1]) // 2))
    return out


def differs(a, b, level=DIFF_LEVEL):
    """True if any pixel moved more than level in a channel (a stack count is enough)."""
    if a.size != b.size:
        return True
    d = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
    return d.point(lambda v: 255 if v > level else 0).getbbox() is not None


def jpeg(img):
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=JPEG_QUALITY)  # baseline: the card's decoder needs it
    return buf.getvalue()


def _ints(v, n):
    return isinstance(v, list) and len(v) == n and all(isinstance(i, int) and not isinstance(i, bool) for i in v)


def clean_rect(v):
    """[x, y, w, h] in virtual screen pixels, or [] if unusable."""
    return list(v) if _ints(v, 4) and v[2] >= 20 and v[3] >= 20 else []


def clean_mark(v):
    return list(v) if _ints(v, 2) else []


# ------------------------------------------------------------------ the loop

class Watcher:
    MIN_GAP = 3.0   # s between two new pictures (E3: a transfer takes 1.5-3 s)
    SAFETY = 60.0   # s: grab the grid anyway, for changes the sig square does not tell
    SETTLE = 0.5    # s after a sig change, so the bag has redrawn

    def __init__(self, grab, clock=time.monotonic, settings=dict):
        self.grab = grab
        self.clock = clock
        self.settings = settings
        self.lock = threading.Lock()
        self._key = None
        self._reset()
        self.seen_at = None
        self.frame_id = 0
        self.frame = None
        self.size = (CARD_W, CARD_H)

    def _reset(self):
        self.visible = False
        self.sig = None
        self.want_at = None
        self.grabbed_at = float("-inf")
        self.made_at = float("-inf")
        self.last = None

    def tick(self):
        st = self.settings() or {}
        rect, mark = clean_rect(st.get("inv_rect")), clean_mark(st.get("inv_mark"))
        if not st.get("inv_on") or not rect or not mark:
            self.visible = False
            return
        now = self.clock()
        key = (tuple(rect), tuple(mark))
        if key != self._key:  # a new region: start over
            self._key = key
            self._reset()
        mx, my = mark
        sig = read_marker(self._grab((mx, my, mx + MARK_W, my + MARK_H)))
        if sig is None:
            self.visible = False
            return
        with self.lock:
            self.seen_at = now
        if not self.visible or not same_sig(sig, self.sig):
            self.want_at = now + self.SETTLE if self.visible else now
        self.visible, self.sig = True, sig
        if self.want_at is None and now - self.grabbed_at >= self.SAFETY:
            self.want_at = now
        if self.want_at is None or now < self.want_at or now - self.made_at < self.MIN_GAP:
            return
        x, y, w, h = rect
        img = self._grab((x, y, x + w, y + h))
        self.want_at = None
        self.grabbed_at = now
        if img is None or (self.last is not None and not differs(img, self.last)):
            return
        self.last = img
        data = jpeg(fit(img))
        with self.lock:
            self.frame, self.frame_id, self.made_at = data, self.frame_id + 1, now

    def _grab(self, bbox):
        try:
            return self.grab(bbox)
        except Exception:  # a locked screen, a display change: try again next second
            return None

    def state(self):
        """{"seen": s since the marker was last seen (0 = now, None = never), "frame_id",
        "jpeg", "w", "h"}."""
        with self.lock:
            seen = None
            if self.seen_at is not None:
                seen = 0 if self.visible else int(self.clock() - self.seen_at)
            return {"seen": seen, "frame_id": self.frame_id, "jpeg": self.frame,
                    "w": self.size[0], "h": self.size[1]}


class Sender:
    """New pictures and the "seen" state to the card (E3). pump() runs in the Deck's
    transfer loop; it sends a picture only while no album cover waits, and stops when one
    comes."""
    STATE_EVERY = 30.0  # s: the card counts on its own between INVSTATE lines

    def __init__(self, watcher, clock=time.monotonic):
        self.watcher = watcher
        self.clock = clock
        self.reset()

    def reset(self):
        """The card (re)connected: it gets the last picture and state again."""
        self.sent_id = None
        self.state_seen = None
        self.state_at = float("-inf")

    def pump(self, dev, cover_waiting=lambda: False):
        if not (dev.hello or {}).get("invv"):
            return
        st = self.watcher.state()
        seen, now = st["seen"], self.clock()
        if seen is not None:
            changed = self.state_seen is None or (seen == 0) != (self.state_seen == 0)
            if (changed or now - self.state_at >= self.STATE_EVERY) and dev.send_inv_state(seen):
                self.state_seen, self.state_at = seen, now
        if not st["jpeg"] or st["frame_id"] == self.sent_id or cover_waiting():
            return
        if dev.send_inv(st["jpeg"], st["w"], st["h"], abort=cover_waiting):
            self.sent_id = st["frame_id"]


# ------------------------------------------------------------------ Windows screen

@contextlib.contextmanager
def _physical_pixels():
    """Per-monitor DPI aware for this thread, so coordinates are real screen pixels (the
    same ones Pillow's ImageGrab uses) on scaled displays too."""
    import ctypes
    user32 = ctypes.windll.user32
    fn = getattr(user32, "SetThreadDpiAwarenessContext", None)
    old = None
    if fn:
        fn.restype = ctypes.c_void_p
        fn.argtypes = [ctypes.c_void_p]
        old = fn(ctypes.c_void_p(-4))  # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2
    try:
        yield
    finally:
        if fn and old:
            fn(ctypes.c_void_p(old))


def virtual_origin():
    import win32api
    with _physical_pixels():
        return win32api.GetSystemMetrics(76), win32api.GetSystemMetrics(77)  # SM_X/YVIRTUALSCREEN


def win_grab(bbox):
    """Copy only bbox (virtual screen pixels) off the screen. Pillow's ImageGrab copies the
    whole screen even for a small bbox."""
    import win32con
    import win32gui
    import win32ui
    x0, y0, x1, y1 = bbox
    w, h = x1 - x0, y1 - y0
    with _physical_pixels():
        hdc = win32gui.GetDC(0)
        src = win32ui.CreateDCFromHandle(hdc)
        mem = src.CreateCompatibleDC()
        bmp = win32ui.CreateBitmap()
        try:
            bmp.CreateCompatibleBitmap(src, w, h)
            mem.SelectObject(bmp)
            mem.BitBlt((0, 0), (w, h), src, (x0, y0), win32con.SRCCOPY)
            bits = bmp.GetBitmapBits(True)
        finally:
            win32gui.DeleteObject(bmp.GetHandle())
            mem.DeleteDC()
            src.DeleteDC()
            win32gui.ReleaseDC(0, hdc)
    return Image.frombuffer("RGB", (w, h), bits, "raw", "BGRX", 0, 1)


def grab_all():
    """(picture of every screen, virtual x, virtual y of its top left)."""
    from PIL import ImageGrab
    img = ImageGrab.grab(all_screens=True)
    ox, oy = virtual_origin()
    return img, ox, oy
