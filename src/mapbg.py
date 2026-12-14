"""Family map background for the Home Pod panel.

Fetches OpenStreetMap raster tiles (with an identifying User-Agent), caches them on
disk, recolours them to a dark style, and stitches/crops them into an 800x800 image.
Tiles are only downloaded when missing or older than TILE_MAX_AGE."""
import os, sys, math, time, urllib.request, io

DATA_DIR = os.environ.get("HOMEPOD_DATA") or os.path.dirname(os.path.abspath(__file__))
TILE_DIR = os.path.join(DATA_DIR, "map-tiles")
# OpenStreetMap's tile policy asks for an identifying User-Agent: set "map_contact" in config.json
# (an email or a URL). The default points at this project.
UA = "HomePodPanel/1.0 (Home Assistant round display; contact: %s)" % (
    os.environ.get("HOMEPOD_MAP_CONTACT") or "https://github.com/vduggins/home-pod-ai")
TILE_MAX_AGE = 30 * 24 * 3600
TILE = 256
SIZE = 800
MAX_TILES_PER_VIEW = 25


def world_px(lat, lon, z):
    n = TILE * (2 ** z)
    x = (lon + 180.0) / 360.0 * n
    lat = max(-85.05, min(85.05, lat))
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return x, y


def haversine_mi(lat1, lon1, lat2, lon2):
    R = 3958.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def choose_view(points, home, all_home, view_w, view_h, pad=70):
    """points: list of (lat, lon). Returns (z, center_x, center_y) in world pixels at z.
    Picks the largest zoom where all points fit in view_w x view_h (minus padding)."""
    zmax = 16 if all_home else 15
    zmin = 3
    pts = list(points) + [home]
    for z in range(zmax, zmin - 1, -1):
        xs, ys = zip(*[world_px(la, lo, z) for la, lo in pts])
        if all_home:
            cx, cy = world_px(home[0], home[1], z)
            # everyone home: close on the house, but keep any spread in view
            if (max(xs) - min(xs)) <= view_w - 2 * pad and (max(ys) - min(ys)) <= view_h - 2 * pad:
                return z, cx, cy
            continue
        if (max(xs) - min(xs)) <= view_w - 2 * pad and (max(ys) - min(ys)) <= view_h - 2 * pad:
            return z, (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    z = zmin
    xs, ys = zip(*[world_px(la, lo, z) for la, lo in pts])
    return z, (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2


def _tile_path(z, x, y):
    return os.path.join(TILE_DIR, str(z), str(x), "%d.png" % y)


def get_tile(z, x, y, budget):
    from PIL import Image
    n = 2 ** z
    if y < 0 or y >= n:
        return None
    x %= n
    p = _tile_path(z, x, y)
    if os.path.exists(p) and time.time() - os.path.getmtime(p) < TILE_MAX_AGE:
        try:
            return Image.open(p).convert("RGB")
        except Exception:
            pass
    if budget[0] <= 0:
        if os.path.exists(p):
            try:
                return Image.open(p).convert("RGB")
            except Exception:
                return None
        return None
    budget[0] -= 1
    try:
        req = urllib.request.Request("https://tile.openstreetmap.org/%d/%d/%d.png" % (z, x, y),
                                     headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            data = r.read()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "wb") as f:
            f.write(data)
        os.replace(p + ".tmp", p)
        time.sleep(0.3)  # be polite
        return Image.open(io.BytesIO(data)).convert("RGB")
    except Exception as e:
        print("tile fetch failed", z, x, y, e)
        if os.path.exists(p):
            try:
                return Image.open(p).convert("RGB")
            except Exception:
                pass
        return None


def darken(img):
    """Turn the light OSM style into a dark one: invert, rotate hue back, desaturate a bit."""
    from PIL import ImageOps, ImageEnhance
    inv = ImageOps.invert(img)
    h, s, v = inv.convert("HSV").split()
    h = h.point(lambda p: (p + 128) % 256)
    from PIL import Image
    out = Image.merge("HSV", (h, s, v)).convert("RGB")
    out = ImageEnhance.Color(out).enhance(0.55)
    out = ImageEnhance.Brightness(out).enhance(0.82)
    # tint slightly toward the panel's blue-black
    tint = Image.new("RGB", out.size, (10, 16, 28))
    return Image.blend(out, tint, 0.18)


def render_map(z, cx, cy, out_path):
    """Stitch tiles around world-pixel centre (cx, cy) at zoom z into SIZE x SIZE."""
    from PIL import Image
    left = cx - SIZE / 2
    top = cy - SIZE / 2
    tx0, ty0 = int(math.floor(left / TILE)), int(math.floor(top / TILE))
    tx1, ty1 = int(math.floor((left + SIZE - 1) / TILE)), int(math.floor((top + SIZE - 1) / TILE))
    canvas = Image.new("RGB", ((tx1 - tx0 + 1) * TILE, (ty1 - ty0 + 1) * TILE), (20, 24, 32))
    budget = [MAX_TILES_PER_VIEW]
    missing = 0
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            t = get_tile(z, tx, ty, budget)
            if t is None:
                missing += 1
                continue
            canvas.paste(t, ((tx - tx0) * TILE, (ty - ty0) * TILE))
    ox, oy = int(round(left - tx0 * TILE)), int(round(top - ty0 * TILE))
    img = canvas.crop((ox, oy, ox + SIZE, oy + SIZE))
    img = darken(img)
    tmp = out_path + ".tmp"
    img.save(tmp, "JPEG", quality=86)
    os.replace(tmp, out_path)
    return missing



if __name__ == "__main__":
    # subprocess entry: render_map(z, cx, cy, out) so PIL memory is freed afterwards
    if len(sys.argv) == 6 and sys.argv[1] == "render":
        try:
            os.nice(10)
        except Exception:
            pass
        render_map(int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5])
