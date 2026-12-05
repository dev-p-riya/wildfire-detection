import math
from collections import Counter

import rasterio

URL = ("https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
       "ESA_WorldCover_10m_2021_v200_{tile}_Map.tif")
NAMES = {10: "Tree cover", 20: "Shrubland", 30: "Grassland", 40: "Cropland",
         50: "Built-up", 60: "Bare", 70: "Snow and ice", 80: "Water",
         90: "Wetland", 95: "Mangroves", 100: "Moss and lichen"}
HALF = 0.0017  # degrees, giving a box a few hundred metres wide


def tile_name(lat, lon):
    # Map files cover 3 x 3 degrees. This works for north and east (India).
    return f"N{math.floor(lat / 3) * 3:02d}E{math.floor(lon / 3) * 3:03d}"


def cover_at(src, lat, lon):
    window = src.window(lon - HALF, lat - HALF, lon + HALF, lat + HALF)
    pixels = src.read(1, window=window, boundless=True, fill_value=0)
    counts = Counter(int(v) for v in pixels.ravel() if v != 0)
    if not counts:
        return "Unknown"
    return NAMES.get(counts.most_common(1)[0][0], "Unknown")


def add_land_cover(events):
    by_tile = {}
    for e in events:
        by_tile.setdefault(tile_name(e.latitude, e.longitude), []).append(e)
    for tile, group in by_tile.items():
        with rasterio.open(URL.format(tile=tile)) as src:
            for e in group:
                e.land_cover = cover_at(src, e.latitude, e.longitude)
                e.save(update_fields=["land_cover"])