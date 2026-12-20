"""Тарыхый карта геометриясы (Genghis сынагы): Natural Earth (public domain) жээк сызыктары → SVG жолдору.

Проекция: equirectangular (cos 40° түзөтүү), борбору (lon 88, lat 41) → (960, 540). Чыныгы географиялык
координаттар (шаарлар, маршруттар) ушул проекция менен пикселге айландырылат. Чек аралар ТАХМИНДИК (отчетто жана
картанын астында жазылат), жээк сызыктары — азыркы (Арал деңизи ж.б. тарыхтан айырмаланат).
"""
from __future__ import annotations

import json
import math
import time
import urllib.request
from pathlib import Path

NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
LON0, LAT0 = 88.0, 41.0
K = 25.0                                  # px / градус кеңдик
COSL = math.cos(math.radians(40.0))


def proj(lon: float, lat: float) -> tuple[float, float]:
    return 960 + (lon - LON0) * K * COSL, 540 - (lat - LAT0) * K


def fetch(name: str, cache: Path) -> dict:
    cache.mkdir(parents=True, exist_ok=True)
    f = cache / name
    if not f.exists():
        last = None
        for i in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(NE + name, headers={"User-Agent": "yta-test"}), timeout=60) as r:
                    f.write_bytes(r.read())
                break
            except Exception as e:                      # noqa: BLE001
                last = e
                time.sleep(2 * (i + 1))
        else:
            raise RuntimeError(f"Natural Earth жүктөлгөн жок: {last}")
    return json.loads(f.read_text(encoding="utf-8"))


def _simplify(pts: list[tuple[float, float]], tol: float) -> list[tuple[float, float]]:
    out = [pts[0]]
    for p in pts[1:]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) >= tol:
            out.append(p)
    if out[-1] != pts[-1]:
        out.append(pts[-1])
    return out


def _paths(gj: dict, bbox: tuple[float, float, float, float], tol: float = 1.2) -> list[str]:
    lo0, la0, lo1, la1 = bbox
    ds: list[str] = []
    for ft in gj["features"]:
        g = ft["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            ring = poly[0]
            xs = [c[0] for c in ring]
            ys = [c[1] for c in ring]
            if max(xs) < lo0 or min(xs) > lo1 or max(ys) < la0 or min(ys) > la1:
                continue
            pts = _simplify([proj(c[0], c[1]) for c in ring], tol)
            if len(pts) < 4:
                continue
            ds.append("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + " Z")
            for hole in poly[1:]:                        # ички көлдөр/деңиздер (мис. Каспий жээктери)
                hp = _simplify([proj(c[0], c[1]) for c in hole], tol)
                if len(hp) >= 4:
                    ds[-1] += " M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in hp) + " Z"
    return ds


# ---- тарыхый маалымат (ТАХМИНДИК чек аралар; шаарлардын координаттары чыныгы) ----
CITIES = {
    "otrar": (68.3, 42.85, "Otrar"), "samarkand": (66.96, 39.65, "Samarkand"), "bukhara": (64.42, 39.77, "Bukhara"),
    "zhongdu": (116.4, 39.9, "Zhongdu (Jin)"), "kashgar": (75.99, 39.47, "Kashgar"), "xian": (108.9, 34.3, "Chang'an"),
    "merv": (62.19, 37.66, "Merv"),
}
MONGOL_1206 = [(88, 50), (100, 52.5), (112, 52), (119, 49.5), (119, 45), (112, 42), (103, 41.8), (96, 43), (90, 45.5)]
KHWARAZM_1218 = [(53, 37.5), (54, 41.5), (60, 45.5), (68, 46), (73, 43.5), (72, 38), (68, 35.5), (62, 34), (56, 34.5)]
MONGOL_TRANSOXIANA_1220 = [(61, 44), (68, 46), (73, 43.5), (71.5, 39), (66, 37.5), (62, 38.5)]
ROUTE_A = [(108, 48.0), (96, 48.2), (85, 48.0), (76, 45.5), (68.3, 42.85)]            # Монголия → Иртыш → Отрар (1218–1219)
ROUTE_B = [(68.3, 42.85), (65.5, 41.0), (64.42, 39.77), (66.96, 39.65)]               # Отрар → Бухара → Самарканд (1220)
SILK_ROAD = [(108.9, 34.3), (101, 37.5), (94.7, 40.1), (84, 41.7), (75.99, 39.47), (66.96, 39.65), (64.42, 39.77), (62.19, 37.66)]


JIN_APPROX = [(106, 36), (112, 41.5), (120, 43), (130, 47), (134, 45), (124, 38), (119, 33), (112, 33)]
MONGOL_1227 = [(60, 44), (70, 50), (88, 54), (110, 54), (130, 50), (124, 38), (120, 35), (108, 35), (95, 37), (80, 37), (68, 38), (62, 40)]
ROUTE_C = [(108, 48.0), (110, 44.5), (111.2, 41.5), (116.4, 39.9)]                      # Монголия → Улуу Дубал → Чжунду (1211–1215)


def P(pts):
    return [list(map(lambda v: round(v, 1), proj(lon, lat))) for lon, lat in pts]


def city(key: str, at: float, dx: float = 16, dy: float = -14) -> dict:
    lon, lat, name = CITIES[key]
    x, y = proj(lon, lat)
    return {"x": round(x, 1), "y": round(y, 1), "label": name, "at": at, "dx": dx, "dy": dy}


def build_map_props(kind: str, seconds: float, cache: Path, seed: str) -> dict:
    land = _paths(fetch("ne_50m_land.geojson", cache), (20, 5, 150, 75))
    lakes = _paths(fetch("ne_50m_lakes.geojson", cache), (40, 20, 130, 60), tol=1.0)
    note = "Approximate historical extents · modern coastlines · Natural Earth (public domain)"
    cx, cy = lambda lon, lat: proj(lon, lat)[0], lambda lon, lat: proj(lon, lat)[1]   # noqa: E731
    if kind == "A":     # 1218–1219: Моңгол жери → Хорезм
        return {"seed": seed, "seconds": seconds, "land": land, "lakes": lakes, "title": "THE KHWARAZMIAN CAMPAIGN", "note": note,
                "regions": [
                    {"label": "MONGOL EMPIRE", "color": "#c0392b", "pts": P(MONGOL_1206), "from": 0.15, "to": 99},
                    {"label": "KHWARAZMIAN EMPIRE", "color": "#2e86c1", "pts": P(KHWARAZM_1218), "from": 0.9, "to": 99}],
                "routes": [{"pts": P(ROUTE_A), "from": 1.5, "to": seconds - 0.2, "color": "#ff8a3d", "label": "Mongol army", "width": 8}],
                "cities": [city("otrar", seconds - 1.4, 18, 34)],
                "dates": [{"text": "1218", "from": 0.2, "to": seconds * 0.5}, {"text": "1219", "from": seconds * 0.5, "to": seconds}],
                "cam": {"z0": 1.0, "z1": 1.32, "x0": 880, "y0": 520, "x1": 640, "y1": 560}}
    if kind == "C":     # 1211–1215: Жинь династиясына каршы жортуул
        return {"seed": seed, "seconds": seconds, "land": land, "lakes": lakes, "title": "THE CAMPAIGN AGAINST THE JIN", "note": note,
                "regions": [{"label": "MONGOL EMPIRE", "color": "#c0392b", "pts": P(MONGOL_1206), "from": 0.1, "to": 99, "dy": -40},
                            {"label": "JIN DYNASTY", "color": "#8e6bbf", "pts": P(JIN_APPROX), "from": 0.7, "to": 99}],
                "routes": [{"pts": P(ROUTE_C), "from": 1.0, "to": seconds - 0.3, "color": "#ff8a3d", "label": "Mongol army", "width": 8}],
                "cities": [city("zhongdu", seconds - 1.1, 16, 38)],
                "dates": [{"text": "1211", "from": 0.2, "to": seconds * 0.5}, {"text": "1215", "from": seconds * 0.5, "to": seconds}],
                "cam": {"z0": 1.0, "z1": 1.38, "x0": 1250, "y0": 520, "x1": 1500, "y1": 590}}
    if kind == "D":     # c.1227: империянын чеги
        return {"seed": seed, "seconds": seconds, "land": land, "lakes": lakes, "title": "THE MONGOL EMPIRE · c.1227", "note": note,
                "regions": [{"label": "MONGOL EMPIRE", "color": "#c0392b", "pts": P(MONGOL_1227), "from": 0.4, "to": 99, "opacity": 0.38}],
                "routes": [], "cities": [city("samarkand", 1.8, 16, 36), city("zhongdu", 1.2, 16, 38)],
                "dates": [{"text": "1227", "from": 0.2, "to": seconds}],
                "cam": {"z0": 1.0, "z1": 1.14, "x0": 1100, "y0": 500, "x1": 1090, "y1": 520}}
    # B: 1220 — Бухара, Самарканд, Жибек жолу
    return {"seed": seed, "seconds": seconds, "land": land, "lakes": lakes, "title": "THE SILK ROAD · 1220", "note": note,
            "regions": [
                {"label": "KHWARAZMIAN EMPIRE", "color": "#2e86c1", "pts": P(KHWARAZM_1218), "from": 0.0, "to": 99, "dy": 150},
                {"label": "MONGOL EMPIRE", "color": "#c0392b", "pts": P(MONGOL_1206), "from": 0.0, "to": 99},
                {"label": "", "color": "#c0392b", "pts": P(MONGOL_TRANSOXIANA_1220), "from": 1.6, "to": 99, "opacity": 0.5}],
            "routes": [
                {"pts": P(SILK_ROAD), "from": 0.2, "to": seconds * 0.55, "color": "#f4d58d", "dashed": True, "label": "Silk Road", "width": 4},
                {"pts": P(ROUTE_B), "from": 1.0, "to": seconds - 0.4, "color": "#ff8a3d", "width": 9}],
            "cities": [city("bukhara", 2.4, -150, -22), city("samarkand", 3.4, 22, 44), city("kashgar", 1.2, 14, 34),
                       city("xian", 1.0, -40, 40)],
            "dates": [{"text": "1220", "from": 0.2, "to": seconds}],
            "cam": {"z0": 1.05, "z1": 1.5, "x0": 1000, "y0": 560, "x1": 600, "y1": 575}}
