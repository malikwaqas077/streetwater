"""Download open data for central Newcastle: Environment Agency 1 m terrain (OGL v3) and OpenStreetMap (ODbL)."""
import json
import pathlib
import time
import urllib.parse
import urllib.request

OUT = pathlib.Path(__file__).parents[1] / "data/raw"
E, N = range(421, 426), range(563, 567)                 # km squares of the National Grid
WCS = "https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-1m/wcs"
COVER = "13787b9a-26a4-4775-8523-806d13af58fc__Lidar_Composite_Elevation_DTM_1m"
BOX = "54.960,-1.690,54.995,-1.595"
QUERY = f"""[out:json][timeout:180];(way["highway"]({BOX});way["building"]({BOX});relation["building"]({BOX});nwr["amenity"]({BOX});nwr["social_facility"]({BOX});
nwr["power"="substation"]({BOX});nwr["railway"~"station|subway_entrance"]({BOX});nwr["shop"~"supermarket|chemist"]({BOX});way["tunnel"]({BOX});way["bridge"]({BOX}););out body geom;"""


def get(url, data=None):
    for wait in (2, 10, 30, 0):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, data, {"User-Agent": "streetwater-demo/0.1"}), timeout=200).read()
        except OSError as e:
            err = e
            time.sleep(wait)
    raise err


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for e in E:
        for n in N:
            f = OUT / f"dtm_{e}_{n}.tif"
            if not f.exists():
                f.write_bytes(get(f"{WCS}?service=WCS&version=2.0.1&request=GetCoverage&coverageId={COVER}&format=image/tiff&subset=E({e}000,{e + 1}000)&subset=N({n}000,{n + 1}000)"))
                print(f.name, f.stat().st_size, flush=True)
    f = OUT / "osm.json"
    if not f.exists():
        f.write_bytes(get("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": QUERY}).encode()))
    print("osm", len(json.loads(f.read_text())["elements"]))
