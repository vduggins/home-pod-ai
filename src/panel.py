#!/usr/bin/env python3
"""Home Pod round touch panel for Home Assistant (GTK3 + cairo, Wayland-native, no browser)."""
import gi, math, json, time, threading, os, sys, datetime, http.client, urllib.parse, subprocess, random
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf
import cairo
import struct, glob
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mapbg

APP_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.expanduser(os.environ.get("HOMEPOD_CONFIG") or "~/.config/homepod-panel/config.json")


def load_config():
    """Read config.json (see config.example.json). With no config the panel starts in demo mode."""
    cfg = {}
    try:
        with open(CONFIG_PATH) as f:
            cfg = json.load(f)
    except FileNotFoundError:
        print("homepod-panel: no config at %s -> starting in DEMO mode (copy config.example.json there)" % CONFIG_PATH,
              file=sys.stderr)
        cfg = {"demo": True}
    except Exception as ex:
        print("homepod-panel: cannot read %s (%s) -> DEMO mode" % (CONFIG_PATH, ex), file=sys.stderr)
        cfg = {"demo": True}
    defaults = {
        "ha_hosts": ["homeassistant.local"],
        "ha_port": 80,
        "token_path": "~/.config/homepod-panel/token",
        "data_dir": "",
        "climates": [{"entity": "climate.downstairs", "label": "Downstairs"},
                     {"entity": "climate.upstairs", "label": "Upstairs"}],
        "fans": [{"entity": "fan.living_room", "label": "Living Room"},
                 {"entity": "fan.bedroom", "label": "Bedroom"}],
        "garage_door": "cover.garage_door",
        "garage_light": "light.garage_light",
        "weather": "weather.home",
        "map_contact": "",
        "idle_mode": "eyes",
        "idle_secs": 30,
        "photo_fill": False,
        "demo": False,
    }
    defaults.update(cfg)
    return defaults


CFG = load_config()
DEMO = bool(CFG["demo"])
HA_HOSTS = list(CFG["ha_hosts"])
HA_PORT = int(CFG["ha_port"])
TOKEN_PATH = os.path.expanduser(CFG["token_path"])
DATA_DIR = os.path.expanduser(CFG["data_dir"]) if CFG["data_dir"] else APP_DIR
os.environ["HOMEPOD_DATA"] = DATA_DIR                 # inherited by mapbg.py / prep-photos.py
os.environ["HOMEPOD_PHOTO_FILL"] = "1" if CFG.get("photo_fill") else "0"   # photos: fill the whole circle (crop) instead of fitting inside
if CFG.get("map_contact"):
    os.environ["HOMEPOD_MAP_CONTACT"] = CFG["map_contact"]
FONT = "Cantarell"
FONT_LIGHT = "DejaVu Sans Light"
W_LIGHT, W_NORM, W_BOLD = 0, 1, 2
POLL_SECS = 5
IDLE_HOME_SECS = 90

E_CLIMATES = [(c["entity"], c["label"].upper()) for c in CFG["climates"]][:2]
E_FANS = [(c["entity"], c["label"]) for c in CFG["fans"]][:2]
E_GARAGE = CFG["garage_door"]
E_GLIGHT = CFG["garage_light"]
E_WEATHER = CFG["weather"]
ALL = [e for e, _ in E_CLIMATES] + [e for e, _ in E_FANS] + [E_GARAGE, E_GLIGHT, E_WEATHER]
PAGES = ["home", "climate0", "climate1", "fans", "garage", "map", "photos"]
MAP_REFRESH_SECS = 45
MAP_IMG = os.path.join(DATA_DIR, "map-cache", "map.jpg")
MAP_STALE_SECS = 6 * 3600
MAP_PERSON_ZOOM = 16      # zoom when tapping a person
MAP_MIN_ZOOM, MAP_MAX_ZOOM = 3, 18
MAP_ZOOM_RESET_SECS = 60  # no touch -> back to fit-all
MAP_VIEW_CY = 290         # screen y of the view centre (map area is above the list)
PHOTO_SRC = os.path.join(DATA_DIR, "photos")
PHOTO_CACHE = os.path.join(DATA_DIR, "photos-cache")
PHOTO_PREP = os.path.join(APP_DIR, "prep-photos.py")
SLIDE_SECS = 15          # time each photo is shown
FADE_SECS = 1.5          # cross-fade duration
IDLE_SLIDESHOW_SECS = int(CFG["idle_secs"])   # no touch -> idle screen (0 disables)
IDLE_MODE = CFG["idle_mode"]         # idle screen: "eyes" (Grok-style eyes), "photos" (slideshow), or "alternate"

BG = (0.031, 0.043, 0.063)
CARD = (0.075, 0.100, 0.135)
CARD2 = (0.110, 0.145, 0.190)
TXT = (0.93, 0.95, 0.97)
DIM = (0.50, 0.56, 0.63)
HEAT = (1.0, 0.54, 0.24)
COOL = (0.29, 0.66, 1.0)
AUTO = (0.62, 0.48, 1.0)
OK = (0.24, 0.86, 0.59)
WARN = (1.0, 0.69, 0.13)
MAP_COLORS = [(0.30, 0.66, 1.0), (1.0, 0.45, 0.62), (0.30, 0.86, 0.60), (1.0, 0.70, 0.20),
              (0.70, 0.52, 1.0), (0.20, 0.82, 0.86), (1.0, 0.52, 0.30), (0.75, 0.85, 0.35)]
BAD = (1.0, 0.36, 0.36)


class HA:
    def __init__(self):
        self.states = {}
        self.last_ok = 0.0
        self.host = None
        self.poke = threading.Event()
        self.lock = threading.Lock()
        self.on_update = None

    def _token(self):
        with open(TOKEN_PATH) as f:
            return f.read().strip()

    def _req(self, method, path, body=None, timeout=6):
        hdr = {"Authorization": "Bearer " + self._token(), "Content-Type": "application/json"}
        hosts = ([self.host] if self.host else []) + [h for h in HA_HOSTS if h != self.host]
        err = None
        for h in hosts:
            try:
                c = http.client.HTTPConnection(h, HA_PORT, timeout=timeout)
                c.request(method, path, body=json.dumps(body) if body is not None else None, headers=hdr)
                r = c.getresponse()
                data = r.read()
                c.close()
                if r.status < 300:
                    self.host = h
                    return json.loads(data) if data else None
                err = RuntimeError("HTTP %s" % r.status)
            except Exception as e:
                err = e
        raise err

    def poll_loop(self):
        while True:
            ok = False
            for e in ALL:
                try:
                    s = self._req("GET", "/api/states/" + e)
                    with self.lock:
                        self.states[e] = s
                    ok = True
                except Exception:
                    pass
            if ok:
                self.last_ok = time.time()
            if self.on_update:
                GLib.idle_add(self.on_update)
            self.poke.wait(POLL_SECS)
            self.poke.clear()

    def call(self, domain, service, data):
        def run():
            try:
                self._req("POST", "/api/services/%s/%s" % (domain, service), data, timeout=25)
            except Exception as ex:
                print("service error", domain, service, ex, file=sys.stderr)
            time.sleep(1.2)
            self.poke.set()
        threading.Thread(target=run, daemon=True).start()

    def get(self, e):
        with self.lock:
            return self.states.get(e)


class DemoHA(HA):
    """Offline demo backend: serves fake entities and three fake people, so the panel can run
    (and be screenshotted) without a Home Assistant server. Enabled with "demo": true."""

    PEOPLE = [  # name, lat, lon, place, battery, driving  (a generic public park, not a real home)
        ("Alex", 40.7739, -73.9712, "Bethesda Terrace", 82, False),
        ("Sam", 40.7794, -73.9691, "Belvedere Castle", 57, False),
        ("Jordan", 40.7681, -73.9819, "Columbus Circle", 34, True),
    ]
    HOME = (40.7829, -73.9654)

    def __init__(self):
        super().__init__()
        self.demo = {}
        d = self.demo
        c0, c1 = E_CLIMATES[0][0], E_CLIMATES[1][0]
        modes = ["heat", "cool", "heat_cool", "off"]
        d[c0] = {"entity_id": c0, "state": "heat_cool", "attributes": {
            "friendly_name": "Downstairs", "current_temperature": 71, "temperature": None,
            "target_temp_low": 68, "target_temp_high": 74, "min_temp": 50, "max_temp": 90,
            "hvac_modes": modes, "hvac_action": "idle", "current_humidity": 42}}
        d[c1] = {"entity_id": c1, "state": "cool", "attributes": {
            "friendly_name": "Upstairs", "current_temperature": 73, "temperature": 72,
            "min_temp": 50, "max_temp": 90, "hvac_modes": modes, "hvac_action": "cooling",
            "current_humidity": 45}}
        for i, (e, _) in enumerate(E_FANS):
            on = i == 0
            d[e] = {"entity_id": e, "state": "on" if on else "off", "attributes": {
                "percentage": 50 if on else 0, "percentage_step": 16.6667, "friendly_name": e}}
        d[E_GARAGE] = {"entity_id": E_GARAGE, "state": "closed", "attributes": {}}
        d[E_GLIGHT] = {"entity_id": E_GLIGHT, "state": "off", "attributes": {}}
        d[E_WEATHER] = {"entity_id": E_WEATHER, "state": "partlycloudy", "attributes": {
            "temperature": 54, "temperature_unit": "\u00b0F", "humidity": 62, "wind_speed": 6, "wind_speed_unit": "mph"}}
        d["zone.home"] = {"entity_id": "zone.home", "state": "zoning", "attributes": {
            "latitude": self.HOME[0], "longitude": self.HOME[1], "radius": 100, "friendly_name": "Home"}}
        for name, lat, lon, place, batt, drv in self.PEOPLE:
            trk = "device_tracker.life360_" + name.lower()
            d[trk] = {"entity_id": trk, "state": "not_home", "last_updated": "", "attributes": {
                "friendly_name": name, "latitude": lat, "longitude": lon, "place": place,
                "battery_level": batt, "driving": drv, "last_seen": ""}}
            d["person." + name.lower()] = {"entity_id": "person." + name.lower(), "state": "not_home",
                "last_updated": "", "attributes": {"friendly_name": name, "latitude": lat, "longitude": lon,
                "source": trk, "device_trackers": [trk]}}

    def _refresh_times(self):
        now = datetime.datetime.now(datetime.timezone.utc)
        for i, (name, *_r) in enumerate(self.PEOPLE):
            ts = (now - datetime.timedelta(minutes=2 + 7 * i)).isoformat()
            self.demo["device_tracker.life360_" + name.lower()]["attributes"]["last_seen"] = ts
            self.demo["person." + name.lower()]["last_updated"] = ts
            self.demo["device_tracker.life360_" + name.lower()]["last_updated"] = ts

    def _req(self, method, path, body=None, timeout=6):
        if method == "GET":
            if path == "/api/states":
                self._refresh_times()
                return [json.loads(json.dumps(v)) for v in self.demo.values()]
            e = path.rsplit("/", 1)[-1]
            if e in self.demo:
                return json.loads(json.dumps(self.demo[e]))
            raise RuntimeError("HTTP 404")
        parts = path.strip("/").split("/")
        if len(parts) == 4 and parts[1] == "services":
            self._service(parts[2], parts[3], body or {})
        return None

    def _service(self, dom, svc, b):
        s = self.demo.get(b.get("entity_id"))
        if not s:
            return
        a = s["attributes"]
        if dom == "climate" and svc == "set_hvac_mode":
            s["state"] = b["hvac_mode"]
            a["hvac_action"] = "idle" if s["state"] != "off" else "off"
        elif dom == "climate" and svc == "set_temperature":
            for k in ("temperature", "target_temp_low", "target_temp_high"):
                if k in b:
                    a[k] = b[k]
        elif dom == "cover":
            s["state"] = "open" if svc == "open_cover" else "closed"
        elif dom == "light":
            s["state"] = "on" if svc == "turn_on" else "off"
        elif dom == "fan":
            p = 0 if svc == "turn_off" else int(b.get("percentage", 0))
            a["percentage"] = p
            s["state"] = "on" if p > 0 else "off"


def rrect(cr, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def mix(a, b, t):
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


def fcntl_ioctl_name(fd):
    import fcntl
    buf = bytearray(256)
    # EVIOCGNAME(256)
    fcntl.ioctl(fd, (2 << 30) | (256 << 16) | (ord("E") << 8) | 0x06, buf)
    return buf.split(b"\x00")[0].decode(errors="replace")


class Panel(Gtk.Window):
    def __init__(self):
        super().__init__(title="homepod-panel")
        self.ha = DemoHA() if DEMO else HA()
        self.ha.on_update = self.on_data
        self.page = 0
        self.pos = 0.0          # fractional page position
        self.drag_x0 = None
        self.drag_y0 = None
        self.dragging = False
        self.drag_dx = 0
        self.pressed = None
        self.buttons = []
        self.ox = 0
        self.local = {}         # optimistic overrides: ent -> (expires, dict)
        self.debounce = {}
        self.confirm_until = 0
        self.last_touch = time.time()
        self.anim = None
        self.bgsurf = None
        self.last_minute = None
        self.photos = []          # cached 800x800 jpeg paths
        self.photo_sig = None
        self.src_sig = None
        self.prep_running = False
        self.slide_cur = None     # (path, surface)
        self.slide_prev = None
        self.slide_order = []
        self.slide_next_at = 0
        self.fade_start = 0
        self.fade_timer = None
        self.idle_slide = False
        self.photo_check_at = 0
        GLib.timeout_add(3000, self.photo_scan)
        self.map_people = []
        self.map_home = None
        self.map_view = None
        self.map_img = None        # (key, surface, buf)
        self.map_img_key = None
        self.map_ok_at = 0
        self.map_err = None
        self.map_lock = threading.Lock()
        threading.Thread(target=self.map_loop, daemon=True).start()
        # zoom state: None = fit everyone; else dict(z, lat, lon, follow=[names] or None, label)
        self.mz = None
        self.mz_touch = 0
        self.map_wake = threading.Event()
        self.map_hits = []        # (x, y, r, names) marker hit areas, screen coords
        self.pinch_until = 0
        self.pinch_start_z = None
        threading.Thread(target=self.touch_reader, daemon=True).start()

        self.set_decorated(False)
        self.set_default_size(800, 800)
        self.img = Gtk.Image()
        self.da = Gtk.EventBox()
        self.da.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK |
                           Gdk.EventMask.BUTTON1_MOTION_MASK | Gdk.EventMask.POINTER_MOTION_MASK)
        self.da.connect("button-press-event", self.on_press)
        self.da.connect("button-release-event", self.on_release)
        self.da.connect("motion-notify-event", self.on_motion)
        self.da.add(self.img)
        self.add(self.da)
        self.dirty = False
        self.size = 800
        self.connect("realize", self.on_realize)
        self.connect("destroy", Gtk.main_quit)
        self.fullscreen()
        self.show_all()
        GLib.idle_add(self.redraw)
        threading.Thread(target=self.ha.poll_loop, daemon=True).start()
        GLib.timeout_add(1000, self.tick)

    def redraw(self):
        if not self.dirty:
            self.dirty = True
            GLib.idle_add(self.render)

    def render(self):
        _gap = time.time() - getattr(self, "_last_render_end", time.time())
        self._gap_acc = getattr(self, "_gap_acc", 0) + _gap
        self.dirty = False
        _ta = time.time()
        _ta = time.time()
        w = self.da.get_allocated_width()
        h = self.da.get_allocated_height()
        S = max(200, min(w, h)) if w > 1 else 800
        self.size = S
        surf = getattr(self, "_surf", None)
        if surf is None or surf.get_width() != S:
            surf = cairo.ImageSurface(cairo.FORMAT_RGB24, S, S)
            self._surf = surf
            self._fb_eyes = False
        cr = cairo.Context(surf)
        try:
            self.draw_all(cr, S)
        except Exception:
            import traceback
            traceback.print_exc()
        surf.flush()
        _tb = time.time()
        eyes = self.idle_slide and getattr(self, "idle_kind", "photos") == "eyes"
        src = np.ndarray((S, S, 4), dtype=np.uint8, buffer=surf.get_data())
        out = getattr(self, "_fb", None)
        partial = (eyes and getattr(self, "_fb_eyes", False) and out is not None
                   and out.shape[0] == S and getattr(self, "eye_draw_box", None) is not None)
        if out is None or out.shape[0] != S:
            out = np.empty((S, S, 4), dtype=np.uint8)
            self._fb = out
            partial = False
        if partial:
            # only convert the union of the previous and current eye bounding boxes
            pb_ = self._fb_box
            cb = self.eye_draw_box
            x0 = max(0, int(math.floor(min(pb_[0], cb[0]))))
            y0 = max(0, int(math.floor(min(pb_[1], cb[1]))))
            x1 = min(S, int(math.ceil(max(pb_[2], cb[2]))))
            y1 = min(S, int(math.ceil(max(pb_[3], cb[3]))))
        else:
            x0, y0, x1, y1 = 0, 0, S, S
        if x1 > x0 and y1 > y0:
            sub = src[y0:y1, x0:x1]
            dst = out[y0:y1, x0:x1]
            dst[:, :, 0] = sub[:, :, 2]
            dst[:, :, 1] = sub[:, :, 1]
            dst[:, :, 2] = sub[:, :, 0]
            dst[:, :, 3] = 255
        self._fb_eyes = eyes
        if not eyes:
            self._eyes_prev_box = None
        if eyes and getattr(self, "eye_draw_box", None) is not None:
            self._fb_box = list(self.eye_draw_box)
        pb = GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(out.tobytes()), GdkPixbuf.Colorspace.RGB, True, 8, S, S, S * 4)
        _tc = time.time()
        self.img.set_from_pixbuf(pb)
        self._t_draw = _tb - _ta
        self._t_conv = _tc - _tb
        return False

    def on_realize(self, *_):
        gw = self.get_window()
        gw.set_cursor(Gdk.Cursor.new_for_display(gw.get_display(), Gdk.CursorType.BLANK_CURSOR))

    def on_data(self):
        self.redraw()
        return False

    # ---- state helpers
    def st(self, e):
        s = self.ha.get(e)
        if not s:
            return None
        s = dict(s)
        s["attributes"] = dict(s.get("attributes", {}))
        loc = self.local.get(e)
        if loc and loc[0] > time.time():
            if "state" in loc[1]:
                s["state"] = loc[1]["state"]
            s["attributes"].update({k: v for k, v in loc[1].items() if k != "state"})
        return s

    def set_local(self, e, d, secs=5):
        cur = self.local.get(e)
        base = dict(cur[1]) if cur and cur[0] > time.time() else {}
        base.update(d)
        self.local[e] = (time.time() + secs, base)

    # ---- photos
    @staticmethod
    def dir_sig(d):
        try:
            out = []
            for n in sorted(os.listdir(d)):
                if n.startswith("."):
                    continue
                st = os.stat(os.path.join(d, n))
                out.append((n, st.st_size, int(st.st_mtime)))
            return tuple(out)
        except FileNotFoundError:
            return ()

    def photo_scan(self):
        sig = self.dir_sig(PHOTO_SRC)
        if sig != self.src_sig and not self.prep_running:
            self.src_sig = sig
            self.prep_running = True
            def run():
                try:
                    subprocess.run([sys.executable, PHOTO_PREP], timeout=600,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except Exception as ex:
                    print("prep error", ex, file=sys.stderr)
                GLib.idle_add(self.prep_done)
            threading.Thread(target=run, daemon=True).start()
        csig = self.dir_sig(PHOTO_CACHE)
        if csig != self.photo_sig:
            self.photo_sig = csig
            self.photos = [os.path.join(PHOTO_CACHE, n) for n, _, _ in csig if n.endswith(".jpg")]
            self.slide_order = []
            if self.slide_cur and self.slide_cur[0] not in self.photos:
                self.slide_cur = None
            self.redraw()
        return True

    def prep_done(self):
        self.prep_running = False
        self.photo_scan()
        return False

    def load_photo(self, path):
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file(path)
            if pb.get_width() != 800 or pb.get_height() != 800:
                pb = pb.scale_simple(800, 800, GdkPixbuf.InterpType.BILINEAR)
            # copy pixbuf pixels (RGB[A], row-major) into a cairo RGB24 surface (native-endian 0xXXRRGGBB)
            pb = pb.copy() if pb.get_rowstride() != pb.get_width() * pb.get_n_channels() else pb
            w, h, nch, rs = pb.get_width(), pb.get_height(), pb.get_n_channels(), pb.get_rowstride()
            px = pb.get_pixels()
            if rs != w * nch:
                px = b"".join(px[y * rs:y * rs + w * nch] for y in range(h))
            n = w * h
            buf = bytearray(n * 4)
            buf[0::4] = px[2::nch]
            buf[1::4] = px[1::nch]
            buf[2::4] = px[0::nch]
            surf = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_RGB24, w, h, w * 4)
            surf.flush()
            del pb
            return (path, surf, buf)   # keep the pixel buffer alive
        except Exception as ex:
            print("photo load error", path, ex, file=sys.stderr)
            return None

    def next_photo_path(self):
        if not self.photos:
            return None
        if len(self.photos) == 1:
            return self.photos[0]
        self.slide_order = [x for x in self.slide_order if x in self.photos]
        if not self.slide_order:
            cur = self.slide_cur[0] if self.slide_cur else None
            order = list(self.photos)
            random.shuffle(order)
            if cur and len(order) > 1 and order[0] == cur:
                order.append(order.pop(0))
            self.slide_order = order
        return self.slide_order.pop(0)

    def slideshow_visible(self):
        return (self.idle_slide and getattr(self, "idle_kind", "photos") != "eyes") or PAGES[self.page] == "photos"

    def slide_advance(self, fade=True):
        nxt = self.next_photo_path()
        if nxt is None:
            self.slide_cur = None
            return
        if self.slide_cur and self.slide_cur[0] == nxt:
            return
        new = self.load_photo(nxt)
        if new is None:
            return
        self.slide_prev = self.slide_cur if fade else None
        self.slide_cur = new
        self.fade_start = time.time() if (fade and self.slide_prev) else 0
        if self.fade_start and not self.fade_timer:
            self.fade_timer = GLib.timeout_add(66, self.fade_step)

    def fade_step(self):
        if not self.fade_start or time.time() - self.fade_start >= FADE_SECS or not self.slideshow_visible():
            self.fade_start = 0
            self.slide_prev = None
            self.fade_timer = None
            self.redraw()
            return False
        self.redraw()
        return True

    def slide_tick(self):
        if not self.slideshow_visible():
            return
        now = time.time()
        if self.slide_cur is None:
            self.slide_advance(fade=False)
            self.slide_next_at = now + SLIDE_SECS
            self.redraw()
        elif now >= self.slide_next_at:
            self.slide_next_at = now + SLIDE_SECS
            if len(self.photos) > 1:
                self.slide_advance(fade=True)
            self.redraw()

    def enter_idle_slide(self):
        self.idle_slide = True
        self.confirm_until = 0
        mode = IDLE_MODE
        if mode == "alternate":
            self.idle_count = getattr(self, "idle_count", 0) + 1
            mode = "eyes" if self.idle_count % 2 else "photos"
        self.idle_kind = mode
        if mode == "eyes":
            self.eyes_start()
            self.redraw()
            return
        if self.slide_cur is None or len(self.photos) > 1:
            self.slide_advance(fade=False)
        self.slide_next_at = time.time() + SLIDE_SECS
        self.redraw()

    def draw_slideshow(self, cr):
        if self.slide_cur is None:
            self.text(cr, "No photos yet", 400, 380, 44, DIM)
            self.text(cr, "Add some to Home Pod Photos on the Mac", 400, 435, 24, DIM)
            return
        cr.set_source_surface(self.slide_cur[1], 0, 0)
        cr.paint()
        if self.slide_prev is not None and self.fade_start:
            a = min(1.0, (time.time() - self.fade_start) / FADE_SECS)
            cr.set_source_surface(self.slide_prev[1], 0, 0)
            cr.paint_with_alpha(1.0 - a)

    # ---- family map
    @staticmethod
    def _parse_ts(s):
        if not s:
            return None
        try:
            return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
        except Exception:
            return None

    def map_fetch(self):
        states = self.ha._req("GET", "/api/states", timeout=15)
        by_id = {s["entity_id"]: s for s in states}
        home = by_id.get("zone.home")
        if not home or home["attributes"].get("latitude") is None:
            raise RuntimeError("zone.home missing")
        hlat, hlon = home["attributes"]["latitude"], home["attributes"]["longitude"]
        zones = {i: s for i, s in by_id.items() if i.startswith("zone.")}
        persons = [s for s in states if s["entity_id"].startswith("person.")]
        linked = set()
        for s in persons:
            linked.update(s["attributes"].get("device_trackers") or [])
            if s["attributes"].get("source"):
                linked.add(s["attributes"]["source"])
        l360 = [s for s in states if s["entity_id"].startswith("device_tracker.life360_")]
        people = []
        for s in persons:
            a = s["attributes"]
            src = by_id.get(a.get("source") or "")
            if not src or "life360" not in src["entity_id"]:
                src = next((by_id[t] for t in (a.get("device_trackers") or []) if "life360" in t and t in by_id), None)
            people.append(self._person_rec(s, src, s["attributes"].get("friendly_name") or s["entity_id"], zones, hlat, hlon))
        for s in l360:
            if s["entity_id"] in linked:
                continue
            nm = s["attributes"].get("friendly_name") or s["entity_id"]
            people.append(self._person_rec(s, s, nm, zones, hlat, hlon))
        people = [x for x in people if x is not None]
        return people, (hlat, hlon)

    def _person_rec(self, s, src, name, zones, hlat, hlon):
        a = s["attributes"]
        lat, lon = a.get("latitude"), a.get("longitude")
        sa = src["attributes"] if src else {}
        if lat is None and src:
            lat, lon = sa.get("latitude"), sa.get("longitude")
        seen = self._parse_ts(sa.get("last_seen")) or self._parse_ts(s.get("last_updated"))
        st = s["state"]
        if st in ("unavailable", "unknown") or lat is None:
            status = "Unavailable"
            lat = lon = None
        elif st == "home":
            status = "Home"
        elif st == "not_home":
            status = None
        else:
            status = st
        place = sa.get("place")
        dist = mapbg.haversine_mi(hlat, hlon, lat, lon) if lat is not None else None
        return {"name": name, "state": st, "lat": lat, "lon": lon, "status": status, "place": place,
                "dist": dist, "seen": seen, "battery": sa.get("battery_level"),
                "driving": bool(sa.get("driving"))}

    def map_loop(self):
        os.makedirs(os.path.dirname(MAP_IMG), exist_ok=True)
        while True:
            try:
                people, home = self.map_fetch()
                located = [x for x in people if x["lat"] is not None]
                with self.map_lock:
                    self.map_people = people
                    self.map_home = home
                z, cx, cy = self.desired_view(people, home, located)
                key = "%d_%d_%d" % (z, round(cx), round(cy))
                if key != self.map_img_key:
                    path = os.path.join(os.path.dirname(MAP_IMG), "map_%s.jpg" % key)
                    if not os.path.exists(path):
                        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "mapbg.py"),
                                        "render", str(z), repr(cx), repr(cy), path], timeout=180,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    img = self.load_photo(path)
                    if img:
                        with self.map_lock:
                            self.map_img = img
                            self.map_img_key = key
                            self.map_view = (z, cx, cy)
                        self._map_cleanup(path)
                with self.map_lock:
                    self.map_people = people
                    self.map_home = home
                    self.map_ok_at = time.time()
                    self.map_err = None
            except Exception as ex:
                self.map_err = str(ex)
                print("map error", ex, file=sys.stderr)
            GLib.idle_add(self.map_redraw)
            self.map_wake.wait(MAP_REFRESH_SECS)
            self.map_wake.clear()

    @staticmethod
    def world_to_latlon(x, y, z):
        n = 256.0 * (2 ** z)
        lon = x / n * 360.0 - 180.0
        lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
        return lat, lon

    def desired_view(self, people, home, located):
        """Return (z, cx, cy) world-pixel centre for the current zoom state."""
        mz = self.mz
        if mz is None:
            all_home = bool(located) and all(x["state"] == "home" for x in located)
            # map area used for fitting: the circle above the list (list starts ~y=540)
            return mapbg.choose_view([(x["lat"], x["lon"]) for x in located], home, all_home, 600, 380, pad=60)
        lat, lon = mz["lat"], mz["lon"]
        if mz.get("follow"):
            pts = [(x["lat"], x["lon"]) for x in people if x["name"] in mz["follow"] and x["lat"] is not None]
            if pts:
                lat = sum(a for a, _ in pts) / len(pts)
                lon = sum(b for _, b in pts) / len(pts)
                mz["lat"], mz["lon"] = lat, lon
        z = mz["z"]
        cx, cy = mapbg.world_px(lat, lon, z)
        # the view centre is drawn at screen y=MAP_VIEW_CY, so shift the world centre down
        cy += 400 - MAP_VIEW_CY
        return z, cx, cy

    def map_current_center(self):
        """(z, lat, lon) of the point currently shown at the view centre."""
        with self.map_lock:
            view = self.map_view
        if view is None:
            return None
        z, cx, cy = view
        lat, lon = self.world_to_latlon(cx, cy - ((400 - MAP_VIEW_CY) if self.mz is not None else 0), z)
        return z, lat, lon

    def map_set_zoom(self, mz):
        self.mz = mz
        self.mz_touch = time.time()
        self.map_wake.set()
        self.redraw()

    def map_reset(self):
        if self.mz is not None:
            self.mz = None
            self.map_wake.set()
            self.redraw()

    def map_zoom_person(self, names):
        with self.map_lock:
            people = list(self.map_people)
        pts = [x for x in people if x["name"] in names and x["lat"] is not None]
        if not pts:
            return
        lat = sum(x["lat"] for x in pts) / len(pts)
        lon = sum(x["lon"] for x in pts) / len(pts)
        z = MAP_PERSON_ZOOM
        if self.mz is not None and self.mz.get("follow") == list(names) and self.mz["z"] >= MAP_PERSON_ZOOM:
            z = self.mz["z"]
        label = " · ".join(self._short_name(n) for n in names)
        self.map_set_zoom({"z": z, "lat": lat, "lon": lon, "follow": list(names), "label": label})

    def map_zoom_by(self, d):
        cur = self.map_current_center()
        if cur is None:
            return
        z, lat, lon = cur
        nz = max(MAP_MIN_ZOOM, min(MAP_MAX_ZOOM, z + d))
        if nz == z and self.mz is not None:
            return
        follow = self.mz.get("follow") if self.mz else None
        label = self.mz.get("label") if self.mz else None
        if follow:
            self.map_set_zoom({"z": nz, "lat": self.mz["lat"], "lon": self.mz["lon"], "follow": follow, "label": label})
        else:
            self.map_set_zoom({"z": nz, "lat": lat, "lon": lon, "follow": None, "label": None})

    # ---- multitouch (pinch) reader: reads the touch device directly (labwc maps touch to mouse)
    def touch_reader(self):
        dev = None
        for p in sorted(glob.glob("/dev/input/event*")):
            try:
                fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK)
            except OSError:
                continue
            try:
                buf = fcntl_ioctl_name(fd)
            except Exception:
                buf = ""
            if "USB2IIC" in buf or "CTP" in buf:
                dev = fd
                break
            os.close(fd)
        if dev is None:
            print("touch reader: touch device not readable; pinch disabled", file=sys.stderr)
            return
        import select
        EV = struct.Struct("llHHi")
        slot = 0
        slots = {}
        dirty = False
        pinch_active = False
        start_dist = None
        last_ratio = 1.0
        new_down = []
        btn_pos = [0, 0]
        btn_down = False
        saw_mt = False
        while True:
            try:
                r, _, _ = select.select([dev], [], [], 1.0)
                if not r:
                    continue
                data = os.read(dev, EV.size * 64)
            except BlockingIOError:
                continue
            except Exception as ex:
                print("touch reader error", ex, file=sys.stderr)
                time.sleep(2)
                continue
            for off in range(0, len(data) - EV.size + 1, EV.size):
                sec, usec, typ, code, val = EV.unpack_from(data, off)
                if typ == 3:  # EV_ABS
                    if code == 0x2F:
                        slot = val
                    elif code == 0x39:
                        if val == -1:
                            slots.pop(slot, None)
                        else:
                            if slot not in slots:
                                new_down.append(slot)
                            slots.setdefault(slot, [0, 0])
                        dirty = True
                    elif code == 0x00:
                        btn_pos[0] = val
                    elif code == 0x01:
                        btn_pos[1] = val
                    elif code == 0x35:
                        slots.setdefault(slot, [0, 0])[0] = val
                    elif code == 0x36:
                        slots.setdefault(slot, [0, 0])[1] = val
                elif typ == 1 and code == 0x14A:  # BTN_TOUCH (fallback for non-MT reports)
                    if val == 1 and not btn_down:
                        btn_down = True
                        if not saw_mt:
                            new_down.append("btn")
                    elif val == 0:
                        btn_down = False
                elif typ == 0 and code == 0:
                    if new_down:
                        mt_new = [n for n in new_down if n != "btn"]
                        if mt_new or not saw_mt:
                            new_down = mt_new if mt_new else new_down
                        else:
                            new_down = []
                    if new_down:
                        if len(slots) <= 1 and len(new_down) == 1:
                            if new_down[0] == "btn":
                                px, py = btn_pos
                            else:
                                px, py = slots.get(new_down[0], btn_pos)
                            GLib.idle_add(self.eyes_evdev_tap, sec + usec / 1e6, px, py)
                        new_down = []
                    if slots:
                        saw_mt = True
                    pts = list(slots.values())
                    if len(pts) >= 2:
                        d = math.hypot(pts[0][0] - pts[1][0], pts[0][1] - pts[1][1])
                        if not pinch_active:
                            pinch_active = True
                            start_dist = max(d, 1)
                            last_ratio = 1.0
                            GLib.idle_add(self.pinch_begin)
                        else:
                            last_ratio = d / start_dist
                        GLib.idle_add(self.pinch_update, last_ratio)
                    elif pinch_active and len(pts) < 2:
                        pinch_active = False
                        GLib.idle_add(self.pinch_end, last_ratio)
                    dirty = False

    def pinch_begin(self):
        if PAGES[self.page] == "map" and not self.idle_slide:
            self.pinch_until = time.time() + 1.0
            cur = self.map_current_center()
            self.pinch_start_z = cur[0] if cur else None
        return False

    def pinch_update(self, ratio):
        if self.pinch_start_z is not None:
            self.pinch_until = time.time() + 1.0
            self.last_touch = time.time()
        return False

    def pinch_end(self, ratio):
        if self.pinch_start_z is None:
            return False
        self.pinch_until = time.time() + 0.6
        steps = int(round(math.log2(max(ratio, 0.01))))
        self.pinch_start_z = None
        if steps != 0 and PAGES[self.page] == "map":
            self.map_zoom_by(steps)
        # cancel any swipe the emulated pointer produced
        self.dragging = False
        self.drag_x0 = None
        self.pressed = None
        if abs(self.pos - self.page) > 0.001:
            self.goto(self.page)
        return False

    def _map_cleanup(self, keep):
        d = os.path.dirname(MAP_IMG)
        files = sorted((os.path.join(d, f) for f in os.listdir(d) if f.startswith("map_") and f.endswith(".jpg")),
                       key=os.path.getmtime, reverse=True)
        for f in files[6:]:
            if f != keep:
                try:
                    os.remove(f)
                except OSError:
                    pass

    def map_redraw(self):
        if PAGES[self.page] == "map" and not self.idle_slide:
            self.redraw()
        return False

    @staticmethod
    def _ago(ts):
        if not ts:
            return ""
        s = max(0, time.time() - ts)
        if s < 90:
            return "just now"
        if s < 3600:
            return "%dm ago" % round(s / 60)
        if s < 86400:
            return "%dh ago" % round(s / 3600)
        return "%dd ago" % round(s / 86400)

    def _short_name(self, n):
        n2 = n[8:] if n.lower().startswith("life360 ") else n
        return n2.split()[0] if n2.split() else n

    def page_map(self, cr):
        with self.map_lock:
            people = list(self.map_people)
            home = self.map_home
            view = self.map_view
            img = self.map_img
            ok_at = self.map_ok_at
        if img is not None:
            cr.set_source_surface(img[1], 0, 0)
            cr.paint()
        else:
            cr.set_source_rgb(*BG)
            cr.paint()
        self.map_hits = []
        # shade top and bottom for text legibility
        g = cairo.LinearGradient(0, 0, 0, 150)
        g.add_color_stop_rgba(0, 0.02, 0.03, 0.05, 0.85)
        g.add_color_stop_rgba(1, 0.02, 0.03, 0.05, 0.0)
        cr.set_source(g)
        cr.rectangle(0, 0, 800, 150)
        cr.fill()
        g = cairo.LinearGradient(0, 470, 0, 560)
        g.add_color_stop_rgba(0, 0.02, 0.03, 0.05, 0.0)
        g.add_color_stop_rgba(1, 0.02, 0.03, 0.05, 0.96)
        cr.set_source(g)
        cr.rectangle(0, 470, 800, 90)
        cr.fill()
        cr.set_source_rgba(0.02, 0.03, 0.05, 0.96)
        cr.rectangle(0, 560, 800, 240)
        cr.fill()
        zoomed = self.mz is not None
        title = "FAMILY"
        self.text(cr, title, 400, 78, 28, TXT, W_BOLD, spacing=5)
        # title tap = fit all
        self.reg("mall", 280, 40, 240, 76)
        if zoomed and self.mz.get("label"):
            self.text(cr, self.mz["label"], 400, 118, 26, WARN, W_BOLD)
        elif zoomed:
            self.text(cr, "Zoom %d" % self.mz["z"], 400, 118, 22, DIM)

        if not people or view is None or home is None:
            msg = "Loading map…" if self.map_err is None else "Map unavailable"
            self.text(cr, msg, 400, 330, 36, DIM)
            return

        z, cx, cy = view
        def scr(lat, lon):
            x, y = mapbg.world_px(lat, lon, z)
            return 400 + (x - cx), 400 + (y - cy)

        # home marker
        hx, hy = scr(*home)
        if 0 < hx < 800 and 0 < hy < 800:
            cr.set_source_rgba(1, 1, 1, 0.92)
            cr.new_sub_path()
            cr.arc(hx, hy, 15, 0, 2 * math.pi)
            cr.fill()
            cr.set_source_rgb(0.08, 0.10, 0.14)
            cr.move_to(hx - 9, hy + 1)
            cr.line_to(hx, hy - 8)
            cr.line_to(hx + 9, hy + 1)
            cr.close_path()
            cr.fill()
            cr.rectangle(hx - 6, hy + 1, 12, 8)
            cr.fill()

        # markers; group people at (almost) the same spot
        groups = []
        for idx, x in enumerate(people):
            if x["lat"] is None:
                continue
            sx, sy = scr(x["lat"], x["lon"])
            for grp in groups:
                if abs(grp[0] - sx) < 26 and abs(grp[1] - sy) < 26:
                    grp[2].append((idx, x))
                    break
            else:
                groups.append([sx, sy, [(idx, x)]])
        labels = []
        for gx, gy, members in groups:
            if not (-20 < gx < 820 and -20 < gy < 820):
                continue
            n = len(members)
            step = 40
            x0 = gx - (n - 1) * step / 2
            for j, (idx, x) in enumerate(members):
                mx = x0 + j * step
                col = MAP_COLORS[idx % len(MAP_COLORS)]
                stale = x["seen"] and time.time() - x["seen"] > MAP_STALE_SECS
                cr.set_source_rgba(0, 0, 0, 0.45)
                cr.new_sub_path()
                cr.arc(mx + 1, gy + 2, 19, 0, 2 * math.pi)
                cr.fill()
                cr.set_source_rgb(1, 1, 1)
                cr.new_sub_path()
                cr.arc(mx, gy, 19, 0, 2 * math.pi)
                cr.fill()
                cr.set_source_rgba(*col, 0.45 if stale else 1.0)
                cr.new_sub_path()
                cr.arc(mx, gy, 16, 0, 2 * math.pi)
                cr.fill()
                nm = self._short_name(x["name"])
                ini = nm[:1].upper()
                self.text(cr, ini, mx, gy - 1, 19, (0.05, 0.06, 0.08), W_BOLD)
                labels.append((mx, gy, nm, col))
                if self.mz and self.mz.get("follow") and x["name"] in self.mz["follow"]:
                    cr.set_source_rgb(*WARN)
                    cr.set_line_width(4)
                    cr.new_sub_path()
                    cr.arc(mx, gy, 24, 0, 2 * math.pi)
                    cr.stroke()
            gnames = [x["name"] for _, x in members]
            for j in range(n):
                self.map_hits.append((x0 + j * step + self.ox, gy, 24, [gnames[j]] if n == 1 else gnames))
            if n > 1:
                self.map_hits.append((gx + self.ox, gy, (n - 1) * step / 2 + 24, gnames))
            if n > 1:
                labels.append((gx, gy, " · ".join(self._short_name(x["name"]) for _, x in members), None))
            else:
                labels.append((gx, gy, self._short_name(members[0][1]["name"]), None))
        labels = [l for l in labels if l[3] is None]
        # home marker on top, so it stays visible when people are at home
        if 0 < hx < 800 and 0 < hy < 800:
            hy2 = hy
            for gx, gy, members in groups:
                half = (len(members) - 1) * 20 + 22
                if abs(gx - hx) < half + 16 and abs(gy - hy) < 40:
                    hy2 = gy - 36
                    break
            cr.set_source_rgba(0, 0, 0, 0.45)
            cr.new_sub_path()
            cr.arc(hx + 1, hy2 + 2, 14, 0, 2 * math.pi)
            cr.fill()
            cr.set_source_rgb(1, 1, 1)
            cr.new_sub_path()
            cr.arc(hx, hy2, 14, 0, 2 * math.pi)
            cr.fill()
            cr.set_source_rgb(0.08, 0.10, 0.14)
            cr.move_to(hx - 8, hy2 + 1)
            cr.line_to(hx, hy2 - 7)
            cr.line_to(hx + 8, hy2 + 1)
            cr.close_path()
            cr.fill()
            cr.rectangle(hx - 5.5, hy2 + 1, 11, 7)
            cr.fill()
        # name labels under markers, skipping ones that would collide
        placed = []
        for mx, gy, nm, col in labels:
            ly = gy + 33
            cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            cr.set_font_size(17)
            w = cr.text_extents(nm).x_advance + 18
            box = (mx - w / 2, ly - 13, mx + w / 2, ly + 13)
            if any(not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3]) for b in placed):
                continue
            placed.append(box)
            rrect(cr, box[0], box[1], w, 26, 13)
            cr.set_source_rgba(0.02, 0.03, 0.05, 0.78)
            cr.fill()
            self.text(cr, nm, mx, ly - 1, 17, TXT, W_BOLD)

        # list
        rows = people[:8]
        cols = 2 if len(rows) > 4 else 1
        per = (len(rows) + cols - 1) // cols
        top, rh = 578, 33
        for i, x in enumerate(rows):
            c, r = divmod(i, per)
            if cols == 2:
                lx = 118 if c == 0 else 408
                avail = 280
            else:
                lx = 200
                avail = 420
            y = top + r * rh
            col = MAP_COLORS[i % len(MAP_COLORS)]
            cr.set_source_rgb(*col)
            cr.new_sub_path()
            cr.arc(lx + 8, y, 8, 0, 2 * math.pi)
            cr.fill()
            name = self._short_name(x["name"])
            ago = self._ago(x["seen"])
            sel = bool(self.mz and self.mz.get("follow") and x["name"] in self.mz["follow"])
            if x["lat"] is not None:
                self.reg("mzp|" + x["name"], lx - 10 + self.ox * 0, y - rh / 2, avail + 10, rh)
            if x["lat"] is None:
                detail = "Unavailable"
            elif x["status"] == "Home":
                detail = "Home"
            elif x["place"]:
                detail = x["place"]
            elif x["status"]:
                detail = x["status"]
            else:
                d = x["dist"]
                detail = ("%.1f mi away" % d) if d is not None and d < 10 else ("%d mi away" % round(d) if d is not None else "Away")
            if x["driving"]:
                detail += " · driving"
            txt = name + "  ·  " + detail + (("  ·  " + ago) if ago else "")
            size = 19
            # shrink to fit
            cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            while size > 13:
                cr.set_font_size(size)
                if cr.text_extents(txt).x_advance <= avail - 24:
                    break
                size -= 1
            if sel:
                cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                cr.set_font_size(size)
                tw = cr.text_extents(txt).x_advance
                rrect(cr, lx + 18, y - 15, min(tw + 14, avail - 12), 30, 15)
                cr.set_source_rgba(*WARN, 0.28)
                cr.fill()
            self.text(cr, txt, lx + 24, y - 1, size, WARN if sel else (TXT if x["lat"] is not None else DIM), W_BOLD if sel else W_NORM, anchor="l")
        # zoom buttons (+ / -) on the right, and All on the left
        self.circle_btn(cr, "mzin", 712, 236, 35, "+", TXT, (0.10, 0.13, 0.18), 44, True)
        self.circle_btn(cr, "mzout", 712, 330, 35, "−", TXT, (0.10, 0.13, 0.18), 44, True)
        if zoomed:
            self.pill_btn(cr, "mall", 52, 236, 92, 56, "All", False, TXT, 24)
        if ok_at and time.time() - ok_at > 300:
            self.text(cr, "Location data not updating", 400, 150, 20, WARN)
        self.text(cr, "© OpenStreetMap contributors", 400, 716, 12, DIM, alpha=0.7)


    # ---- Grok-style eyes screensaver (v3: flat, dark eyes, morphing shapes, fluid eased motion)
    EYE_GRAY = 0x94 / 255.0
    EYE_DARK = 0x16 / 255.0
    EYE_RIM_MARGIN = 12
    EYE_TILT = math.radians(-35.0)
    # shapes: per eye (dx, dy, w, h, rot, corner) relative to the pair centre; corner >= min(w,h)/2 -> pill/circle
    EYE_SHAPES = {
        "pill":   [(-92, 0, 104, 214, 0.0, 52), (96, 0, 76, 214, 0.0, 38)],
        "circle": [(-96, 0, 150, 150, 0.0, 75), (100, 0, 118, 118, 0.0, 59)],
        "tilt":   [(-80, 34, 100, 214, EYE_TILT, 50), (92, -40, 72, 214, EYE_TILT, 36)],
        "slit":   [(-92, 0, 30, 200, 0.0, 15), (96, 0, 22, 200, 0.0, 11)],
    }
    EYE_NOTICE_SECS = 3.5     # no tap -> back to wandering
    EYE_DOUBLE_SECS = 0.6     # two taps within this...
    EYE_DOUBLE_PX = 150       # ...and this distance = double tap -> home
    EYE_SLIT_SECS = 0.3       # ease into / out of the centre "||" slit
    EYE_DRAG_TAU = 0.10       # drag-follow low-pass time constant (s)

    def eyes_start(self):
        now = time.time()
        self.eye_notice_until = 0
        self.eye_finger_down = False
        self.eye_pos = [0.0, 0.0]
        self.eye_to = [0.0, 0.0]
        self.eye_mv = None                 # active move tween (from, to, t0, dur)
        self.eye_shape = [list(e) for e in self.EYE_SHAPES["pill"]]
        self.eye_shape_tw = None           # active shape tween (from, to, t0, dur)
        self.eye_shape_name = "pill"
        self.eye_slit_seq = None           # centre blink: slit -> pill
        self.eye_drag_goal = None
        self.eye_next = now + 1.0
        self.eye_last_t = now
        self.eye_drift_ph = random.uniform(0, 6.28)
        self.eyes_bg = None
        self._eye_bcache = {}
        self._eye_settled = False
        # generation counter: any older tick chain still pending stops itself
        self.eye_gen = getattr(self, "eye_gen", 0) + 1
        gen = self.eye_gen
        self.eye_timer = GLib.timeout_add(33, lambda: self.eyes_tick(gen))

    @staticmethod
    def eyes_ease(t):
        t = 0.0 if t < 0 else (1.0 if t > 1 else t)
        return t * t * t * (t * (t * 6 - 15) + 10)      # smootherstep

    # ---- geometry helpers
    def eyes_outline(self, shape, ox, oy):
        pts = []
        for (dx, dy, w, h, rot, rad) in shape:
            hw, hh = w / 2.0, h / 2.0
            r = max(0.5, min(rad, hw, hh))
            loc = []
            for (sx, sy, a0) in ((hw - r, -(hh - r), -math.pi / 2), (hw - r, hh - r, 0.0),
                                 (-(hw - r), hh - r, math.pi / 2), (-(hw - r), -(hh - r), math.pi)):
                for i in range(7):
                    a = a0 + (math.pi / 2) * i / 6
                    loc.append((sx + r * math.cos(a), sy + r * math.sin(a)))
            c, s = math.cos(rot), math.sin(rot)
            for (u, v) in loc:
                pts.append((ox + dx + u * c - v * s, oy + dy + u * s + v * c))
        return pts

    def eyes_shape_key(self, shape):
        return tuple(round(v, 0) for e in shape for v in e)

    def eyes_clamp(self, ox, oy, shape=None):
        """Scale offset (ox, oy) along its own direction so both eyes stay inside the circle
        with EYE_RIM_MARGIN from the rim."""
        shape = shape or self.eye_shape
        R = 400.0 - self.EYE_RIM_MARGIN
        q = ox * ox + oy * oy
        if q < 1e-9:
            return ox, oy
        key = self.eyes_shape_key(shape)
        pts = self._eye_bcache.get(key)
        if pts is None:
            pts = self.eyes_outline(shape, 0.0, 0.0)
            if len(self._eye_bcache) > 400:
                self._eye_bcache.clear()
            self._eye_bcache[key] = pts
        s = 1.0
        for (px, py) in pts:
            c = px * px + py * py - R * R
            b = px * ox + py * oy
            disc = b * b - q * c
            if disc < 0:
                continue
            sm = (-b + math.sqrt(disc)) / q
            if sm < s:
                s = sm
        s = max(0.0, s)
        return ox * s, oy * s

    def eyes_shape_for(self, tx, ty):
        d = math.hypot(tx, ty)
        if d < 45:
            return "pill"
        ang = math.degrees(math.atan2(-ty, tx))     # screen angle, CCW from +x
        if 15 <= ang <= 80:
            return "tilt"                            # looking up-right
        return "circle"                              # looking toward the edges

    # ---- tweens
    def eyes_shape_to(self, name, dur, now=None):
        now = time.time() if now is None else now
        self.eye_shape_tw = ([list(e) for e in self.eye_shape],
                             [list(e) for e in self.EYE_SHAPES[name]], now, max(0.05, dur))
        self.eye_shape_name = name

    def eyes_set_target(self, tx, ty, dur=None, tap=False, shape=None):
        now = time.time()
        shape = shape or self.eyes_shape_for(tx, ty)
        tx, ty = self.eyes_clamp(tx, ty, self.EYE_SHAPES[shape])
        dist = math.hypot(tx - self.eye_pos[0], ty - self.eye_pos[1])
        if dur is None:
            if tap:
                dur = 0.35 + 0.15 * min(1.0, dist / 500.0)
            else:
                dur = 0.40 + 0.40 * min(1.0, dist / 500.0)
        self.eye_mv = (list(self.eye_pos), [tx, ty], now, dur)
        self.eye_to = [tx, ty]
        self.eye_drag_goal = None
        centre_return = shape == "pill" and math.hypot(tx, ty) < 45 and dist > 60
        self.eye_slit_seq = None
        if centre_return:
            # ease into the thin "||" slit, then ease back out to the upright pills
            self.eyes_shape_to("slit", self.EYE_SLIT_SECS, now)
            self.eye_slit_seq = ("in", now + self.EYE_SLIT_SECS)
        else:
            self.eyes_shape_to(shape, dur, now)
        self._eye_settled = False
        return dur

    def eyes_look_at(self, x, y, quick=True):
        """Glide the eyes toward screen point (x, y). quick=False: drag-follow (low-pass)."""
        dx, dy = x - 400.0, y - 400.0
        d = math.hypot(dx, dy)
        if quick:
            if d < 1:
                self.eyes_set_target(0.0, 0.0, tap=True)
                return
            k = min(1.0, d / 260.0)
            self.eyes_set_target(dx / d * 600.0 * k, dy / d * 600.0 * k, tap=True)
        else:
            if d < 1:
                goal = (0.0, 0.0)
            else:
                k = min(1.0, d / 260.0)
                goal = (dx / d * 600.0 * k, dy / d * 600.0 * k)
            shape = self.eyes_shape_for(*goal)
            goal = self.eyes_clamp(goal[0], goal[1], self.EYE_SHAPES[shape])
            if self.eye_drag_goal is None:
                self.eye_mv = None
                self.eye_slit_seq = None
            self.eye_drag_goal = list(goal)
            self.eye_to = list(goal)
            if shape != self.eye_shape_name:
                self.eyes_shape_to(shape, 0.45)
            self._eye_settled = False

    def eyes_notice(self, x, y):
        self.eyes_look_at(x, y, quick=True)
        self.eye_notice_until = time.time() + self.EYE_NOTICE_SECS
        self.eye_tracking = True

    def eyes_end_notice(self):
        self.eye_notice_until = 0
        self.eye_tracking = False
        self.eye_next = time.time() + random.uniform(0.8, 1.5)

    def eyes_pick_target(self):
        now = time.time()
        cx, cy = self.eye_pos
        r = random.random()
        if r < 0.15:
            tx, ty = 0.0, 0.0                                   # dead centre
        elif r < 0.75:
            # nearby next target: modest step from where the eyes are
            ang = random.uniform(0, 2 * math.pi)
            m = random.uniform(90, 240)
            tx, ty = cx + m * math.cos(ang), cy + m * math.sin(ang)
            if math.hypot(tx, ty) > 420:
                tx, ty = tx * 0.6, ty * 0.6
        else:
            # occasional bigger sweep
            ang = random.uniform(0, 2 * math.pi)
            m = random.uniform(0.6, 1.0) * 600.0
            tx, ty = m * math.cos(ang), m * math.sin(ang)
        dur = self.eyes_set_target(tx, ty)
        self.eye_next = now + dur + random.uniform(1.0, 3.0)

    def eyes_tick(self, gen=None):
        if gen is not None and gen != getattr(self, "eye_gen", None):
            return False
        if not (self.idle_slide and getattr(self, "idle_kind", "") == "eyes"):
            self.eye_timer = None
            return False
        now = time.time()
        dt = min(0.2, max(0.001, now - self.eye_last_t))
        self.eye_last_t = now
        if getattr(self, "eye_notice_until", 0) and now > self.eye_notice_until and not getattr(self, "eye_finger_down", False):
            self.eyes_end_notice()
        busy_move = self.eye_mv is not None
        if (now >= self.eye_next and not getattr(self, "eye_notice_until", 0) and not busy_move
                and self.eye_drag_goal is None):
            self.eyes_pick_target()
        moving = False
        # position
        if self.eye_drag_goal is not None:
            a = 1.0 - math.exp(-dt / self.EYE_DRAG_TAU)
            for i in range(2):
                self.eye_pos[i] += (self.eye_drag_goal[i] - self.eye_pos[i]) * a
            if math.hypot(self.eye_pos[0] - self.eye_drag_goal[0], self.eye_pos[1] - self.eye_drag_goal[1]) > 0.5:
                moving = True
            if not getattr(self, "eye_finger_down", False):
                self.eye_drag_goal = None
        elif self.eye_mv is not None:
            frm, to, t0, dur = self.eye_mv
            t = (now - t0) / dur
            e = self.eyes_ease(t)
            self.eye_pos = [frm[i] + (to[i] - frm[i]) * e for i in range(2)]
            if t >= 1.0:
                self.eye_mv = None
            else:
                moving = True
        # centre slit sequence
        if self.eye_slit_seq and now >= self.eye_slit_seq[1]:
            self.eyes_shape_to("pill", self.EYE_SLIT_SECS, now)
            self.eye_slit_seq = None
        # shape
        if self.eye_shape_tw is not None:
            frm, to, t0, dur = self.eye_shape_tw
            t = (now - t0) / dur
            e = self.eyes_ease(t)
            self.eye_shape = [[frm[i][j] + (to[i][j] - frm[i][j]) * e for j in range(6)] for i in range(2)]
            if t >= 1.0:
                self.eye_shape_tw = None
            else:
                moving = True
        # keep inside the circle with the current (possibly in-between) shape
        cx, cy = self.eyes_clamp(self.eye_pos[0], self.eye_pos[1])
        self.eye_pos = [cx, cy]
        # slight smooth idle drift while holding a gaze
        drift = [0.0, 0.0]
        if not moving and self.eye_mv is None and self.eye_drag_goal is None:
            ph = now * 0.55 + self.eye_drift_ph
            drift = [5.0 * math.sin(ph), 4.0 * math.sin(ph * 0.73 + 1.3)]
        dx_, dy_ = self.eyes_clamp(self.eye_pos[0] + drift[0], self.eye_pos[1] + drift[1])
        shown = [dx_, dy_]
        if shown != getattr(self, "eye_shown", None):
            self.eye_shown = shown
            drift_changed = True
        else:
            drift_changed = False
        animating = moving or bool(self.eye_slit_seq)
        if animating or drift_changed or not getattr(self, "_eye_settled", False):
            self.redraw()
        self._eye_settled = not animating
        # steady ~30 fps during any motion/morph/drift; slow only when fully still
        if animating:
            delay = 33
        elif drift_changed:
            delay = 16
        else:
            delay = 120
        self.eye_timer = GLib.timeout_add(delay, lambda: self.eyes_tick(gen))
        return False

    def eyes_round_rect(self, cr, w, h, r):
        hw, hh = w / 2.0, h / 2.0
        r = max(0.5, min(r, hw, hh))
        cr.new_sub_path()
        cr.arc(hw - r, -(hh - r), r, -math.pi / 2, 0)
        cr.arc(hw - r, hh - r, r, 0, math.pi / 2)
        cr.arc(-(hw - r), hh - r, r, math.pi / 2, math.pi)
        cr.arc(-(hw - r), -(hh - r), r, math.pi, 3 * math.pi / 2)
        cr.close_path()

    def eyes_bounds(self):
        ox, oy = getattr(self, "eye_shown", None) or getattr(self, "eye_pos", [0.0, 0.0])
        box = [800, 800, 0, 0]
        for (dx, dy, w, h, rot, rad) in self.eye_shape:
            ext = math.hypot(w, h) / 2 + 3
            cx, cy = 400 + ox + dx, 400 + oy + dy
            box = [min(box[0], cx - ext), min(box[1], cy - ext), max(box[2], cx + ext), max(box[3], cy + ext)]
        return box

    def draw_eyes(self, cr):
        if getattr(self, "eyes_bg", None) is None:
            surf = cairo.ImageSurface(cairo.FORMAT_RGB24, 800, 800)
            c = cairo.Context(surf)
            c.set_source_rgb(0, 0, 0)
            c.paint()
            c.arc(400, 400, 400, 0, 2 * math.pi)
            c.set_source_rgb(self.EYE_GRAY, self.EYE_GRAY, self.EYE_GRAY)
            c.fill()
            self.eyes_bg = surf
        ub = None
        if (self.size == 800 and getattr(self, "_eyes_prev_box", None) is not None
                and getattr(self, "_eyes_drawn_bg", None) is self.eyes_bg):
            pb_ = self._eyes_prev_box
            cb = self.eyes_bounds()
            ub = (max(0, int(math.floor(min(pb_[0], cb[0])))), max(0, int(math.floor(min(pb_[1], cb[1])))),
                  min(self.size, int(math.ceil(max(pb_[2], cb[2])))), min(self.size, int(math.ceil(max(pb_[3], cb[3])))))
        cr.save()
        if ub is not None:
            cr.rectangle(ub[0], ub[1], ub[2] - ub[0], ub[3] - ub[1])
            cr.clip()
        cr.set_source_surface(self.eyes_bg, 0, 0)
        cr.paint()
        cr.restore()
        self._eyes_drawn_bg = self.eyes_bg
        ox, oy = getattr(self, "eye_shown", None) or getattr(self, "eye_pos", [0.0, 0.0])
        cr.set_source_rgb(self.EYE_DARK, self.EYE_DARK, self.EYE_DARK)
        box = [800, 800, 0, 0]
        for (dx, dy, w, h, rot, rad) in self.eye_shape:
            cr.save()
            cr.translate(400 + ox + dx, 400 + oy + dy)
            cr.rotate(rot)
            self.eyes_round_rect(cr, w, h, rad)
            cr.fill()
            cr.restore()
            ext = math.hypot(w, h) / 2 + 3
            cx, cy = 400 + ox + dx, 400 + oy + dy
            box = [min(box[0], cx - ext), min(box[1], cy - ext), max(box[2], cx + ext), max(box[3], cy + ext)]
        self.eye_draw_box = box
        self._eyes_prev_box = list(box)

    # ---- tick / idle
    def tick(self):
        try:
            with open("/tmp/hp-goto") as f:
                cmd = f.read().strip()
            os.remove("/tmp/hp-goto")
            if cmd.startswith("idle"):
                self.last_touch = time.time() - 1000
            if cmd.startswith("page"):
                self.goto(int(cmd[4:5]))
            if cmd.startswith("zoom "):
                self.map_zoom_person(cmd[5:].split("|"))
            if cmd.endswith("confirm"):
                self.confirm_until = time.time() + 30
            if cmd.startswith("swipe"):
                class Ev2: pass
                e0 = Ev2(); e0.x = 600.0; e0.y = 400.0
                self.on_press(None, e0)
                for i in range(1, 9):
                    ei = Ev2(); ei.x = 600.0 - i * 40; ei.y = 400.0
                    self.on_motion(None, ei)
                self.on_release(None, ei)
            if cmd.startswith("dtap "):
                _, tx, ty = cmd.split()
                class EvD: pass
                evd = EvD()
                s_ = self.size / 800.0
                w_ = self.da.get_allocated_width(); h_ = self.da.get_allocated_height()
                evd.x = float(tx) * s_ + (w_ - self.size) / 2
                evd.y = float(ty) * s_ + (h_ - self.size) / 2
                def rel():
                    self.on_release(None, evd)
                    return False
                self.on_press(None, evd)
                GLib.timeout_add(60, rel)
                def again():
                    self.on_press(None, evd)
                    GLib.timeout_add(60, rel)
                    return False
                GLib.timeout_add(220, again)
            if cmd.startswith("tap "):
                _, tx, ty = cmd.split()
                class Ev: pass
                ev = Ev()
                s = self.size / 800.0
                w = self.da.get_allocated_width(); h = self.da.get_allocated_height()
                ev.x = float(tx) * s + (w - self.size) / 2
                ev.y = float(ty) * s + (h - self.size) / 2
                self.on_press(None, ev)
                GLib.timeout_add(120, lambda: (self.on_release(None, ev), False)[1])
            self.redraw()
        except FileNotFoundError:
            pass
        except Exception as ex:
            print("debug hook", ex)
        now = datetime.datetime.now()
        m = now.strftime("%H%M")
        if self.page == 0 and m != self.last_minute:
            self.redraw()
        self.last_minute = m
        if self.confirm_until and time.time() > self.confirm_until:
            self.confirm_until = 0
            self.redraw()
        idle = time.time() - self.last_touch
        if self.idle_slide:
            pass
        elif IDLE_SLIDESHOW_SECS and idle > IDLE_SLIDESHOW_SECS and not self.dragging:
            self.enter_idle_slide()
        elif self.page != 0 and not self.dragging and idle > IDLE_HOME_SECS:
            self.goto(0)
        if self.mz is not None and PAGES[self.page] == "map" and time.time() - max(self.last_touch, self.mz_touch) > MAP_ZOOM_RESET_SECS:
            self.map_reset()
        if self.mz is not None and PAGES[self.page] != "map" and not self.dragging:
            self.map_reset()
        self.slide_tick()
        return True

    # ---- navigation
    def goto(self, p):
        self.idle_slide = False
        p = max(0, min(len(PAGES) - 1, p))
        if PAGES[p] != "map" or p != self.page:
            if self.mz is not None and (PAGES[p] != "map"):
                self.mz = None
                self.map_wake.set()
        self.page = p
        self.confirm_until = 0
        if self.anim:
            GLib.source_remove(self.anim)
        self.anim = GLib.timeout_add(16, self.step_anim)

    def step_anim(self):
        d = self.page - self.pos
        if abs(d) < 0.004:
            self.pos = float(self.page)
            self.anim = None
            self.redraw()
            return False
        self.pos += d * 0.32
        self.redraw()
        return True

    # ---- input
    def xy(self, ev):
        w = self.da.get_allocated_width()
        h = self.da.get_allocated_height()
        S = self.size
        s = S / 800.0
        return (ev.x - (w - S) / 2) / s, (ev.y - (h - S) / 2) / s, s

    def hit(self, x, y):
        for (bx, by, bw, bh, bid) in reversed(self.buttons):
            if bx <= x <= bx + bw and by <= y <= by + bh:
                return bid
        return None

    def on_press(self, w, ev):
        x, y, s = self.xy(ev)
        self.last_touch = time.time()
        if time.time() < getattr(self, "eye_exit_swallow_until", 0):
            return True                      # leftover GTK events from the double tap that exited
        if self.idle_slide:
            self.drag_x0 = None
            if getattr(self, "idle_kind", "photos") == "eyes":
                now = time.time()
                last = getattr(self, "eye_last_tap", None)
                if last and now - last[0] <= self.EYE_DOUBLE_SECS and math.hypot(x - last[1], y - last[2]) <= self.EYE_DOUBLE_PX:
                    self.eye_last_tap = None
                    self.eyes_double_tap_exit()    # double tap -> home, right on the second press
                    return True
                # single tap: look there right away (every tap retargets)
                self.idle_exit = False
                self.eye_last_tap = (now, x, y)
                self.eye_finger_down = True
                self.eye_press_xy = (x, y)
                self.eyes_notice(x, y)
                self.redraw()
                return True
            self.idle_exit = True
            return True
        self.idle_exit = False
        self.drag_x0, self.drag_y0 = x, y
        self.dragging = False
        self.drag_dx = 0
        self.t0 = time.time()
        if self.anim:
            GLib.source_remove(self.anim)
            self.anim = None
        self.pressed = self.hit(x, y)
        self.redraw()
        return True

    def on_motion(self, w, ev):
        if self.idle_slide and getattr(self, "eye_finger_down", False) and not getattr(self, "idle_exit", False):
            x, y, s = self.xy(ev)
            self.eyes_look_at(x, y, quick=False)
            self.eye_notice_until = time.time() + self.EYE_NOTICE_SECS
            self.redraw()
            return True
        if self.drag_x0 is None:
            return True
        x, y, s = self.xy(ev)
        dx = x - self.drag_x0
        if not self.dragging and abs(dx) > 18 and abs(dx) > abs(y - self.drag_y0):
            self.dragging = True
            self.pressed = None
        if self.dragging:
            self.drag_dx = dx
            self.pos = max(-0.25, min(len(PAGES) - 0.75, self.page - dx / 800.0))
            self.redraw()
        return True

    def eyes_double_tap_exit(self):
        self.idle_exit = False
        self.eye_notice_until = 0
        self.eye_finger_down = False
        self.eye_drag_goal = None
        self.eye_last_tap = None
        self.idle_slide = False
        self.page = 0
        self.pos = 0.0
        self.drag_x0 = None
        self.pressed = None
        self.eye_exit_swallow_until = time.time() + 0.35
        self.last_touch = time.time()
        self.redraw()

    def eyes_evdev_tap(self, kt, dx, dy):
        # Called on the GTK thread for each new single-finger touch-down seen on evdev.
        # kt: kernel event timestamp (s); dx, dy: device coordinates (0..4096).
        if not (self.idle_slide and getattr(self, "idle_kind", "") == "eyes"):
            self.evdev_last_down = None
            return False
        last = getattr(self, "evdev_last_down", None)
        scale = 800.0 / 4096.0
        if (last and 0 <= kt - last[0] <= self.EYE_DOUBLE_SECS
                and math.hypot(dx - last[1], dy - last[2]) * scale <= self.EYE_DOUBLE_PX):
            self.evdev_last_down = None
            self.eyes_double_tap_exit()
        else:
            self.evdev_last_down = (kt, dx, dy)
        return False

    def on_release(self, w, ev):
        self.last_touch = time.time()
        if time.time() < getattr(self, "eye_exit_swallow_until", 0) and not self.idle_slide:
            return True
        if self.idle_slide and getattr(self, "eye_finger_down", False) and not getattr(self, "idle_exit", False):
            self.eye_finger_down = False
            self.eye_notice_until = time.time() + self.EYE_NOTICE_SECS
            return True
        if getattr(self, "idle_exit", False):
            self.idle_exit = False
            self.eye_notice_until = 0
            self.eye_finger_down = False
            self.idle_slide = False
            self.page = 0
            self.pos = 0.0
            self.redraw()
            return True
        if self.drag_x0 is None:
            return True
        x, y, s = self.xy(ev)
        self.last_touch = time.time()
        if time.time() < self.pinch_until:
            self.dragging = False
            self.drag_x0 = None
            self.pressed = None
            if abs(self.pos - self.page) > 0.001:
                self.goto(self.page)
            self.redraw()
            return True
        if self.dragging:
            dt = max(0.05, time.time() - self.t0)
            v = self.drag_dx / dt
            if self.drag_dx < -140 or (self.drag_dx < -50 and v < -500):
                self.page = min(len(PAGES) - 1, self.page + 1)
            elif self.drag_dx > 140 or (self.drag_dx > 50 and v > 500):
                self.page = max(0, self.page - 1)
            self.goto(self.page)
        else:
            bid = self.hit(x, y)
            if time.time() < self.pinch_until:
                bid = None
            if bid and bid == self.pressed:
                self.act(bid)
            elif not bid and self.pressed is None and PAGES[self.page] == "map" and time.time() >= self.pinch_until:
                best = None
                for (hx, hy, hr, names) in self.map_hits:
                    d = math.hypot(x - hx, y - hy)
                    if d <= hr + 8 and (best is None or d < best[0]):
                        best = (d, names)
                if best:
                    self.map_zoom_person(best[1])
        self.pressed = None
        self.drag_x0 = None
        self.dragging = False
        self.redraw()
        return True

    # ---- actions
    def act(self, bid):
        p = bid.split("|")
        k = p[0]
        if k == "nav":
            self.goto(int(p[1]))
        elif k == "mzin":
            self.map_zoom_by(1)
        elif k == "mzout":
            self.map_zoom_by(-1)
        elif k == "mall":
            self.map_reset()
        elif k == "mzp":
            self.map_zoom_person([bid.split("|", 1)[1]])
        elif k == "mzg":
            self.map_zoom_person(bid.split("|")[1:])
        elif k == "tadj":
            self.adjust_temp(p[1], int(p[2]))
        elif k == "tmode":
            self.set_local(p[1], {"state": p[2]}, 6)
            self.ha.call("climate", "set_hvac_mode", {"entity_id": p[1], "hvac_mode": p[2]})
        elif k == "fan":
            self.adjust_fan(p[1], int(p[2]))
        elif k == "gask":
            self.confirm_until = time.time() + 10
        elif k == "gcancel":
            self.confirm_until = 0
        elif k == "gdo":
            self.confirm_until = 0
            s = self.st(E_GARAGE)
            cur = s["state"] if s else None
            if cur == "closed":
                self.set_local(E_GARAGE, {"state": "opening"}, 4)
                self.ha.call("cover", "open_cover", {"entity_id": E_GARAGE})
            elif cur == "open":
                self.set_local(E_GARAGE, {"state": "closing"}, 4)
                self.ha.call("cover", "close_cover", {"entity_id": E_GARAGE})
        elif k == "glight":
            s = self.st(E_GLIGHT)
            on = s and s["state"] == "on"
            self.set_local(E_GLIGHT, {"state": "off" if on else "on"}, 4)
            self.ha.call("light", "turn_off" if on else "turn_on", {"entity_id": E_GLIGHT})
        self.redraw()

    def adjust_temp(self, e, d):
        s = self.st(e)
        if not s or s["state"] in ("off", "unavailable", "unknown"):
            return
        a = s["attributes"]
        lo, hi = a.get("min_temp", 50), a.get("max_temp", 90)
        if s["state"] == "heat_cool" and a.get("target_temp_low") is not None:
            l, h = a["target_temp_low"] + d, a["target_temp_high"] + d
            if l < lo or h > hi:
                return
            self.set_local(e, {"target_temp_low": l, "target_temp_high": h}, 6)
            payload = {"entity_id": e, "target_temp_low": l, "target_temp_high": h}
        else:
            t = a.get("temperature")
            if t is None:
                return
            t = max(lo, min(hi, t + d))
            self.set_local(e, {"temperature": t}, 6)
            payload = {"entity_id": e, "temperature": t}
        if e in self.debounce:
            GLib.source_remove(self.debounce[e])
        def send():
            self.debounce.pop(e, None)
            self.ha.call("climate", "set_temperature", payload)
            return False
        self.debounce[e] = GLib.timeout_add(900, send)

    def adjust_fan(self, e, d):
        s = self.st(e)
        if not s or s["state"] == "unavailable":
            return
        a = s["attributes"]
        step = a.get("percentage_step") or 16.6667
        n = int(round(100 / step))
        pct = a.get("percentage") or 0
        if s["state"] == "off":
            pct = 0
        lvl = int(round(pct / step))
        lvl = max(0, min(n, lvl + d))
        if lvl == 0:
            self.set_local(e, {"state": "off", "percentage": 0}, 5)
            self.ha.call("fan", "turn_off", {"entity_id": e})
        else:
            p = min(100, int(round(lvl * step)))
            self.set_local(e, {"state": "on", "percentage": p}, 5)
            self.ha.call("fan", "set_percentage", {"entity_id": e, "percentage": p})

    # ---- drawing primitives
    def text(self, cr, s, x, y, size, color=TXT, weight=W_NORM, anchor="c", spacing=0, alpha=1.0):
        if weight == W_LIGHT and size >= 60:
            cr.select_font_face(FONT_LIGHT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        else:
            cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if weight == W_BOLD else cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(size)
        if spacing:
            w = sum(cr.text_extents(ch).x_advance for ch in s) + spacing * (len(s) - 1)
        else:
            w = cr.text_extents(s).x_advance
        bx = x - w / 2 if anchor == "c" else (x if anchor == "l" else x - w)
        by = y + size * 0.36
        cr.set_source_rgba(color[0], color[1], color[2], alpha)
        if spacing:
            px = bx
            for ch in s:
                cr.move_to(px, by)
                cr.show_text(ch)
                px += cr.text_extents(ch).x_advance + spacing
        else:
            cr.move_to(bx, by)
            cr.show_text(s)
        return w

    def reg(self, bid, x, y, w, h):
        if bid:
            self.buttons.append((x + self.ox, y, w, h, bid))

    def circle_btn(self, cr, bid, cx, cy, r, label, color=TXT, fill=CARD2, size=64, enabled=True):
        pr = self.pressed == bid and enabled
        f = mix(fill, (1, 1, 1), 0.18) if pr else fill
        cr.arc(cx, cy, r, 0, 2 * math.pi)
        cr.set_source_rgb(*f)
        cr.fill()
        cr.arc(cx, cy, r - 1, 0, 2 * math.pi)
        cr.set_source_rgba(1, 1, 1, 0.06)
        cr.set_line_width(2)
        cr.stroke()
        self.text(cr, label, cx, cy - 3, size, color, W_LIGHT, alpha=1.0 if enabled else 0.3)
        if enabled:
            self.reg(bid, cx - r - 6, cy - r - 6, 2 * r + 12, 2 * r + 12)

    def pill_btn(self, cr, bid, x, y, w, h, label, active=False, accent=TXT, size=26, enabled=True):
        pr = self.pressed == bid
        fill = mix(accent, BG, 0.15) if active else CARD2
        if pr:
            fill = mix(fill, (1, 1, 1), 0.18)
        rrect(cr, x, y, w, h, h / 2)
        cr.set_source_rgb(*fill)
        cr.fill()
        self.text(cr, label, x + w / 2, y + h / 2 - 1, size, TXT if active else DIM,
                  W_BOLD if active else W_NORM, alpha=1.0 if enabled else 0.35)
        if enabled:
            self.reg(bid, x - 3, y - 3, w + 6, h + 6)

    def title(self, cr, s):
        self.text(cr, s, 400, 100, 28, DIM, W_BOLD, spacing=5)

    # ---- weather icons
    def cloud(self, cr, cx, cy, sc, col):
        cr.set_source_rgb(*col)
        for ax, ay, ar in ((-22, 6, 16), (2, -8, 22), (26, 4, 18)):
            cr.new_sub_path()
            cr.arc(cx + ax * sc, cy + ay * sc, ar * sc, 0, 2 * math.pi)
        cr.fill()
        rrect(cr, cx - 38 * sc, cy + 2 * sc, 82 * sc, 20 * sc, 10 * sc)
        cr.fill()

    def sun(self, cr, cx, cy, sc, col=(1.0, 0.8, 0.25)):
        cr.set_source_rgb(*col)
        cr.new_sub_path()
        cr.arc(cx, cy, 20 * sc, 0, 2 * math.pi)
        cr.fill()
        cr.set_line_width(4 * sc)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(8):
            a = i * math.pi / 4
            cr.move_to(cx + math.cos(a) * 29 * sc, cy + math.sin(a) * 29 * sc)
            cr.line_to(cx + math.cos(a) * 40 * sc, cy + math.sin(a) * 40 * sc)
        cr.stroke()

    def weather_icon(self, cr, cond, cx, cy, sc):
        grey = (0.62, 0.68, 0.75)
        dark = (0.45, 0.51, 0.58)
        if cond in ("sunny",):
            self.sun(cr, cx, cy, sc)
        elif cond in ("clear-night",):
            cr.set_source_rgb(0.85, 0.88, 1.0)
            cr.arc(cx, cy, 30 * sc, 0, 2 * math.pi)
            cr.fill()
            cr.set_source_rgb(*BG)
            cr.arc(cx + 14 * sc, cy - 10 * sc, 26 * sc, 0, 2 * math.pi)
            cr.fill()
        elif cond in ("partlycloudy",):
            self.sun(cr, cx - 14 * sc, cy - 14 * sc, sc * 0.8)
            self.cloud(cr, cx + 8 * sc, cy + 10 * sc, sc * 0.9, grey)
        else:
            self.cloud(cr, cx, cy - (8 * sc if cond in ("rainy", "pouring", "snowy", "snowy-rainy", "lightning", "lightning-rainy", "hail") else 0), sc, dark if cond in ("pouring", "lightning-rainy", "lightning") else grey)
            if cond in ("rainy", "pouring", "lightning-rainy", "snowy-rainy"):
                cr.set_source_rgb(*COOL)
                cr.set_line_width(4 * sc)
                cr.set_line_cap(cairo.LINE_CAP_ROUND)
                for i in (-20, 0, 20):
                    cr.move_to(cx + i * sc, cy + 28 * sc)
                    cr.line_to(cx + (i - 6) * sc, cy + 42 * sc)
                cr.stroke()
            if cond in ("snowy", "snowy-rainy", "hail"):
                cr.set_source_rgb(0.9, 0.95, 1)
                for i in (-20, 0, 20):
                    cr.arc(cx + i * sc, cy + 36 * sc, 4 * sc, 0, 2 * math.pi)
                    cr.fill()
            if cond in ("lightning", "lightning-rainy"):
                cr.set_source_rgb(1, 0.85, 0.2)
                cr.move_to(cx + 4 * sc, cy + 10 * sc)
                cr.line_to(cx - 10 * sc, cy + 34 * sc)
                cr.line_to(cx + 2 * sc, cy + 34 * sc)
                cr.line_to(cx - 6 * sc, cy + 52 * sc)
                cr.line_to(cx + 16 * sc, cy + 26 * sc)
                cr.line_to(cx + 4 * sc, cy + 26 * sc)
                cr.close_path()
                cr.fill()
            if cond in ("fog", "windy", "windy-variant"):
                cr.set_source_rgb(*grey)
                cr.set_line_width(5 * sc)
                cr.set_line_cap(cairo.LINE_CAP_ROUND)
                for i in (28, 40):
                    cr.move_to(cx - 34 * sc, cy + i * sc)
                    cr.line_to(cx + 34 * sc, cy + i * sc)
                cr.stroke()

    # ---- pages
    def page_home(self, cr):
        now = datetime.datetime.now()
        h = now.hour % 12 or 12
        tm = "%d:%02d" % (h, now.minute)
        ap = "AM" if now.hour < 12 else "PM"
        # time with AM/PM tail
        w = self.text(cr, tm, 400 - 24, 292, 176, TXT, W_LIGHT, anchor="c")
        self.text(cr, ap, 400 - 24 + w / 2 + 12, 330, 38, DIM, W_BOLD, anchor="l")
        self.text(cr, now.strftime("%A, %B ") + str(now.day), 400, 408, 40, TXT, W_NORM)
        # weather
        ws = self.st(E_WEATHER)
        if ws and ws["state"] not in ("unavailable", "unknown"):
            a = ws["attributes"]
            cond = ws["state"]
            self.weather_icon(cr, cond, 285, 535, 1.25)
            unit = a.get("temperature_unit", "°F")
            t = a.get("temperature")
            self.text(cr, ("%d" % round(t) + "°") if t is not None else "--", 400, 530, 92, TXT, W_LIGHT, anchor="l")
            nice = cond.replace("-", " ").replace("partlycloudy", "partly cloudy").title()
            self.text(cr, nice, 400, 596, 30, DIM, anchor="l")
            ex = []
            if a.get("humidity") is not None:
                ex.append("%d%% humidity" % round(a["humidity"]))
            if a.get("wind_speed") is not None:
                ex.append("%d %s wind" % (round(a["wind_speed"]), a.get("wind_speed_unit", "mph")))
            self.text(cr, "  ·  ".join(ex), 400, 650, 24, DIM, alpha=0.8)
        else:
            self.text(cr, "Weather unavailable", 400, 540, 32, DIM)
        # indoor summary
        parts = []
        for e, n in E_CLIMATES:
            s = self.st(e)
            if s and s["attributes"].get("current_temperature") is not None:
                parts.append("%s %d°" % (n.title(), round(s["attributes"]["current_temperature"])))
        if parts:
            self.text(cr, "   ·   ".join(parts), 400, 170, 26, DIM)
        g = self.st(E_GARAGE)
        if g and g["state"] not in ("closed",):
            self.text(cr, "Garage " + g["state"], 400, 128, 26, WARN, W_BOLD)
        if time.time() - self.ha.last_ok > 20:
            cr.arc(400, 215, 7, 0, 2 * math.pi)
            cr.set_source_rgb(*BAD)
            cr.fill()
            self.text(cr, "Home Assistant offline", 400, 245, 22, BAD)

    def page_climate(self, cr, idx):
        e, name = E_CLIMATES[idx]
        self.text(cr, name, 400, 200, 30, DIM, W_BOLD, spacing=5)
        s = self.st(e)
        if not s or s["state"] == "unavailable":
            self.text(cr, "Unavailable", 400, 400, 40, DIM)
            return
        a = s["attributes"]
        mode = s["state"]
        lo, hi = a.get("min_temp", 50), a.get("max_temp", 90)
        accent = {"heat": HEAT, "cool": COOL, "heat_cool": AUTO}.get(mode, DIM)
        cx, cy, R = 400, 400, 336
        a0, a1 = math.radians(150), math.radians(390)
        def ang(t):
            t = max(lo, min(hi, t))
            return a0 + (a1 - a0) * (t - lo) / float(hi - lo)
        cr.set_line_width(22)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_source_rgb(0.085, 0.115, 0.15)
        cr.new_sub_path()
        cr.arc(cx, cy, R, a0, a1)
        cr.stroke()
        if mode == "heat_cool" and a.get("target_temp_low") is not None:
            tl, th = a["target_temp_low"], a["target_temp_high"]
            cr.set_source_rgb(*AUTO)
            cr.new_sub_path()
            cr.arc(cx, cy, R, ang(tl), ang(th))
            cr.stroke()
            big = "%d–%d" % (round(tl), round(th))
            tsize = 120
            for t, col in ((tl, HEAT), (th, COOL)):
                cr.set_source_rgb(*col)
                cr.new_sub_path()
                cr.arc(cx + R * math.cos(ang(t)), cy + R * math.sin(ang(t)), 17, 0, 2 * math.pi)
                cr.fill()
        else:
            t = a.get("temperature")
            if mode != "off" and t is not None:
                cr.set_source_rgb(*accent)
                cr.new_sub_path()
                cr.arc(cx, cy, R, a0, ang(t))
                cr.stroke()
                cr.set_source_rgb(1, 1, 1)
                cr.new_sub_path()
                cr.arc(cx + R * math.cos(ang(t)), cy + R * math.sin(ang(t)), 17, 0, 2 * math.pi)
                cr.fill()
                cr.set_source_rgb(*accent)
                cr.new_sub_path()
                cr.arc(cx + R * math.cos(ang(t)), cy + R * math.sin(ang(t)), 10, 0, 2 * math.pi)
                cr.fill()
            big = ("%d°" % round(t)) if (t is not None and mode != "off") else "OFF"
            tsize = 168 if big != "OFF" else 110
        cur = a.get("current_temperature")
        if cur is not None:
            ca = ang(cur)
            cr.set_source_rgb(0.95, 0.97, 1.0)
            cr.set_line_width(5)
            cr.move_to(cx + (R - 20) * math.cos(ca), cy + (R - 20) * math.sin(ca))
            cr.line_to(cx + (R + 20) * math.cos(ca), cy + (R + 20) * math.sin(ca))
            cr.stroke()
        self.text(cr, "SET TEMPERATURE" if mode != "off" else "", 400, 262, 20, DIM, W_BOLD, spacing=3)
        self.text(cr, big, 400, 385, tsize, TXT if mode != "off" else DIM, W_LIGHT)
        sub = []
        if cur is not None:
            sub.append("Now %d°" % round(cur))
        if a.get("current_humidity") is not None:
            sub.append("%d%%" % round(a["current_humidity"]))
        self.text(cr, "  ·  ".join(sub), 400, 490, 30, TXT)
        act = a.get("hvac_action")
        if act and act != "off":
            self.text(cr, act.replace("_", " ").title(), 400, 535, 26, accent if act in ("heating", "cooling") else DIM, W_BOLD)
        en = mode != "off"
        self.circle_btn(cr, "tadj|%s|-1" % e, 168, 400, 62, "–", TXT, CARD2, 72, en)
        self.circle_btn(cr, "tadj|%s|1" % e, 632, 400, 62, "+", TXT, CARD2, 72, en)
        modes = [m for m in ("heat", "cool", "heat_cool", "off") if m in a.get("hvac_modes", [])]
        lab = {"heat": "Heat", "cool": "Cool", "heat_cool": "Auto", "off": "Off"}
        col = {"heat": HEAT, "cool": COOL, "heat_cool": AUTO, "off": (0.45, 0.5, 0.56)}
        pw, gap = 122, 8
        tw = len(modes) * pw + (len(modes) - 1) * gap
        x = 400 - tw / 2
        for m in modes:
            self.pill_btn(cr, "tmode|%s|%s" % (e, m), x, 620, pw, 58, lab[m], mode == m, col[m], 26)
            x += pw + gap

    def page_fans(self, cr):
        self.title(cr, "FANS")
        y = 165
        for e, name in E_FANS:
            s = self.st(e)
            rrect(cr, 120, y, 560, 205, 34)
            cr.set_source_rgb(*CARD)
            cr.fill()
            self.text(cr, name, 400, y + 38, 30, TXT, W_BOLD)
            if not s or s["state"] == "unavailable":
                self.text(cr, "Unavailable", 400, y + 120, 34, DIM)
            else:
                a = s["attributes"]
                step = a.get("percentage_step") or 16.6667
                n = int(round(100 / step))
                pct = 0 if s["state"] == "off" else (a.get("percentage") or 0)
                lvl = int(round(pct / step))
                self.circle_btn(cr, "fan|%s|-1" % e, 215, y + 125, 50, "–", TXT, CARD2, 60, lvl > 0)
                self.circle_btn(cr, "fan|%s|1" % e, 585, y + 125, 50, "+", TXT, CARD2, 60, lvl < n)
                if lvl == 0:
                    self.text(cr, "Off", 400, y + 118, 64, DIM, W_LIGHT)
                else:
                    self.text(cr, str(lvl), 400, y + 112, 76, OK, W_LIGHT)
                for i in range(n):
                    bw = 24
                    bx = 400 - (n * (bw + 6) - 6) / 2 + i * (bw + 6)
                    rrect(cr, bx, y + 163, bw, 8, 4)
                    cr.set_source_rgb(*(OK if i < lvl else (0.15, 0.19, 0.24)))
                    cr.fill()
            y += 232

    def page_garage(self, cr):
        self.title(cr, "GARAGE")
        g = self.st(E_GARAGE)
        state = g["state"] if g else "unavailable"
        col = {"closed": OK, "open": WARN, "opening": COOL, "closing": COOL}.get(state, DIM)
        label = {"closed": "CLOSED", "open": "OPEN", "opening": "OPENING", "closing": "CLOSING"}.get(state, "UNAVAILABLE")
        hint = {"closed": "Tap to open", "open": "Tap to close"}.get(state, "")
        cx, cy, r = 400, 355, 175
        pr = self.pressed == "gask" and state in ("closed", "open")
        cr.arc(cx, cy, r, 0, 2 * math.pi)
        cr.set_source_rgb(*mix(CARD, col, 0.22 if not pr else 0.4))
        cr.fill()
        cr.arc(cx, cy, r - 2, 0, 2 * math.pi)
        cr.set_source_rgb(*col)
        cr.set_line_width(7)
        cr.stroke()
        # door icon
        dx, dy, dw, dh = cx - 62, cy - 115, 124, 84
        cr.set_source_rgb(*col)
        cr.set_line_width(6)
        cr.move_to(dx - 12, dy + dh)
        cr.line_to(dx - 12, dy)
        cr.line_to(cx, dy - 26)
        cr.line_to(dx + dw + 12, dy)
        cr.line_to(dx + dw + 12, dy + dh)
        cr.stroke()
        openness = {"closed": 1.0, "open": 0.1, "opening": 0.5, "closing": 0.5}.get(state, 1.0)
        cr.set_line_width(5)
        for i in range(4):
            yy = dy + 8 + i * 20
            if yy - dy < dh * openness + 4:
                cr.move_to(dx, yy)
                cr.line_to(dx + dw, yy)
        cr.stroke()
        self.text(cr, label, cx, cy + 62, 58, col, W_BOLD)
        if hint:
            self.text(cr, hint, cx, cy + 118, 26, DIM)
        if state in ("closed", "open"):
            self.reg("gask", cx - r, cy - r, 2 * r, 2 * r)
        ls = self.st(E_GLIGHT)
        if ls and ls["state"] != "unavailable":
            on = ls["state"] == "on"
            self.pill_btn(cr, "glight", 250, 590, 300, 70, "Light  " + ("ON" if on else "OFF"), on, WARN, 28)
        if self.confirm_until:
            cr.save()
            cr.arc(400, 400, 400, 0, 2 * math.pi)
            cr.set_source_rgba(0.02, 0.03, 0.04, 0.94)
            cr.fill()
            cr.restore()
            self.buttons = [b for b in self.buttons if b[4] not in ("gask", "glight")]
            verb = "Open" if state == "closed" else "Close"
            self.text(cr, verb + " garage door?", 400, 270, 56, TXT, W_BOLD)
            self.text(cr, "Make sure the path is clear", 400, 340, 28, DIM)
            self.pill_btn(cr, "gcancel", 145, 440, 240, 120, "Cancel", False, DIM, 36)
            self.pill_btn(cr, "gdo", 415, 440, 240, 120, "Confirm", True, WARN if state == "closed" else OK, 36)

    # ---- main draw
    def make_bg(self, size):
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, 800, 800)
        c = cairo.Context(surf)
        c.set_source_rgb(0, 0, 0)
        c.paint()
        g = cairo.RadialGradient(400, 330, 40, 400, 400, 400)
        g.add_color_stop_rgb(0, 0.075, 0.10, 0.14)
        g.add_color_stop_rgb(1, *BG)
        c.arc(400, 400, 400, 0, 2 * math.pi)
        c.set_source(g)
        c.fill()
        return surf

    def draw_all(self, cr, S):
        s = S / 800.0
        cr.set_source_rgb(0, 0, 0)
        cr.paint()
        cr.scale(s, s)
        if self.bgsurf is None:
            self.bgsurf = self.make_bg(800)
        cr.set_source_surface(self.bgsurf, 0, 0)
        cr.paint()
        cr.arc(400, 400, 400, 0, 2 * math.pi)
        cr.clip()
        self.buttons = []
        for i, name in enumerate(PAGES):
            off = (i - self.pos) * 800
            if abs(off) >= 800:
                continue
            cr.save()
            cr.translate(off, 0)
            self.ox = off
            if name == "home":
                self.page_home(cr)
            elif name.startswith("climate"):
                self.page_climate(cr, int(name[-1]))
            elif name == "fans":
                self.page_fans(cr)
            elif name == "garage":
                self.page_garage(cr)
            elif name == "map":
                self.page_map(cr)
            elif name == "photos":
                if not self.idle_slide:
                    if self.slide_cur is None:
                        self.slide_advance(fade=False)
                    self.draw_slideshow(cr)
            cr.restore()
        self.ox = 0
        if self.idle_slide:
            self.buttons = []
            if getattr(self, "idle_kind", "photos") == "eyes":
                self.draw_eyes(cr)
                return
            if self.slide_cur is None:
                self.slide_advance(fade=False)
            self.draw_slideshow(cr)
            return
        # page dots
        n = len(PAGES)
        for i in range(n):
            x = 400 + (i - (n - 1) / 2) * 30
            near = max(0.0, 1 - abs(i - self.pos))
            cr.arc(x, 738, 5 + 3 * near, 0, 2 * math.pi)
            cr.set_source_rgba(0.93, 0.95, 0.97, 0.25 + 0.7 * near)
            cr.fill()
        # ring
        cr.arc(400, 400, 396, 0, 2 * math.pi)
        cr.set_source_rgba(1, 1, 1, 0.07)
        cr.set_line_width(4)
        cr.stroke()


def main():
    p = Panel()
    Gtk.main()


if __name__ == "__main__":
    main()

