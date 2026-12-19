"""Fixed-resolution Natural Earth center-point masks. Uses planar lon/lat."""
import bisect
import hashlib
import json
from functools import lru_cache

from .core import ROOT
from .grid import Grid


@lru_cache(1)
def polygons():
    data = (ROOT/"data/ne_110m_land.geojson").read_bytes()
    if hashlib.sha256(data).hexdigest() != "9e0729ee253ca7d7a5c4ae9395fb1902264c5377c52e224d13dd85010e2835d9":
        raise ValueError("unexpected land layer")
    features = json.loads(data)["features"]
    result = []
    for feature in features:
        geometry = feature["geometry"]
        if geometry["type"] != "Polygon":
            raise ValueError("unexpected geometry")
        rings = geometry["coordinates"]
        xs, ys = zip(*rings[0])
        result.append(((min(xs), max(xs), min(ys), max(ys)), rings))
    return result


def pixels(box, w, h, land=False):
    west, south, east, north = box
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90 and w>0 and h>0):
        raise ValueError("expected a nonwrapping window and positive shape")
    active = [(bounds,rings) for bounds,rings in polygons() if bounds[0] <= east and
              bounds[1] >= west and bounds[2] <= north and bounds[3] >= south]
    longitudes = [west+(i+.5)*(east-west)/w for i in range(w)]
    inside = set()
    for j in range(h):
        y = north-(j+.5)*(north-south)/h
        for (_,_,y0,y1),rings in active:
            if not y0 <= y <= y1:
                continue
            crossings = sorted(xa+(xb-xa)*(y-ya)/(yb-ya) for poly in rings
                               for (xa,ya),(xb,yb) in zip(poly,poly[1:])
                               if (ya>y)!=(yb>y))
            if len(crossings)%2:
                raise ValueError("unpaired polygon crossing")
            for a,b in zip(crossings[::2],crossings[1::2]):
                i0 = bisect.bisect_left(longitudes,a)
                i1 = bisect.bisect_left(longitudes,b)
                inside.update((i,j) for i in range(i0,i1))
    if land:
        return inside
    return {(i,j) for i in range(w) for j in range(h)}-inside


def coast_grid(box, w, h, land=False, source=0):
    return Grid.from_pixels(pixels(box,w,h,land),source=source)
