import json
import math
import re
from datetime import datetime

import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

VERIFY_SSL = False  # set True once your certificate chain works

MAPSERVER = "https://www.gis.nrw.de/arcgis/rest/services/immobilien/"

SERVICES = {
    "boden": {
        "mode": "identify",
        "url": MAPSERVER + "boris_nw_bodenrichtwerte_current/MapServer/identify",
        "layers": "visible:21,18,15,12,9,6,3,0",
    },
    "immo": {
        "mode": "query",
        "url": MAPSERVER + "boris_nw_immobilienrichtwerte_current/MapServer",
        "layer_id": None,   # <- fill in from the network tab: .../MapServer/<ID>/query
        "where": "hist = 'false'",
    },
}

LAYERS = "visible:21,18,15,12,9,6,3,0"
NOMINATIM = "https://nominatim.openstreetmap.org/search"
HEADERS = {"User-Agent": "property-valuation-dashboard/1.0 (personal use)"}

# ---------- lat/lon -> EPSG:25832 (pure Python) ----------
_A = 6378137.0
_F = 1 / 298.257222101
_N = _F / (2 - _F)
_K0, _E0, _LON0 = 0.9996, 500000.0, math.radians(9.0)
_AA = _A / (1 + _N) * (1 + _N**2 / 4 + _N**4 / 64 + _N**6 / 256)
_ALPHA = (
    _N / 2 - 2 * _N**2 / 3 + 5 * _N**3 / 16 + 41 * _N**4 / 180,
    13 * _N**2 / 48 - 3 * _N**3 / 5 + 557 * _N**4 / 1440,
    61 * _N**3 / 240 - 103 * _N**4 / 140,
    49561 * _N**4 / 161280,
)


def latlon_to_utm32(lat, lon):
    phi, dlam = math.radians(lat), math.radians(lon) - _LON0
    c = 2 * math.sqrt(_N) / (1 + _N)
    t = math.sinh(math.atanh(math.sin(phi)) - c * math.atanh(c * math.sin(phi)))
    xi_p = math.atan2(t, math.cos(dlam))
    eta_p = math.atanh(math.sin(dlam) / math.sqrt(1 + t * t))
    xi = xi_p + sum(a * math.sin(2 * j * xi_p) * math.cosh(2 * j * eta_p)
                    for j, a in enumerate(_ALPHA, 1))
    eta = eta_p + sum(a * math.cos(2 * j * xi_p) * math.sinh(2 * j * eta_p)
                      for j, a in enumerate(_ALPHA, 1))
    return _E0 + _K0 * _AA * eta, _K0 * _AA * xi


# ---------- geocoding (address or zip only) ----------
def geocode(query: str) -> dict | None:
    query = query.strip()
    params = {"format": "jsonv2", "addressdetails": 1, "limit": 1,
              "countrycodes": "de"}
    if re.fullmatch(r"\d{5}", query):
        params["postalcode"] = query
        params["country"] = "Germany"
    else:
        params["q"] = query
    r = requests.get(NOMINATIM, params=params, headers=HEADERS, timeout=15)
    r.raise_for_status()
    hits = r.json()
    if not hits:
        return None
    h = hits[0]
    a = h.get("address", {})
    return {
        "lat": float(h["lat"]),
        "lon": float(h["lon"]),
        "display_name": h.get("display_name", ""),
        "road": a.get("road", ""),
        "suburb": a.get("suburb") or a.get("city_district") or a.get("quarter") or "",
        "postcode": a.get("postcode", ""),
        "city": a.get("city") or a.get("town") or a.get("village") or a.get("municipality") or "",
        "zip_only": bool(re.fullmatch(r"\d{5}", query)),
    }

def identify(lat, lon, kind="boden", *, layers=None, layer_defs=None, url=None,
             half_extent_m=5.15, tolerance=0, timeout=20) -> dict:
    """ArcGIS identify for a BORIS NRW service.

    kind:       "boden" or "immo"
    layers:     override, e.g. "visible:1,2" or "all:3,4"
    layer_defs: optional per-layer filter, e.g. "0:hist = 'false'"
    url:        override the endpoint entirely
    """
    if kind not in SERVICES:
        raise ValueError(f"kind must be one of {list(SERVICES)}")
    cfg = SERVICES[kind]
    x, y = latlon_to_utm32(lat, lon)
    h = half_extent_m
    data = {
        "geometry": json.dumps({"spatialReference": {"wkid": 25832}, "x": x, "y": y}),
        "geometryType": "esriGeometryPoint",
        "tolerance": tolerance,
        "mapExtent": json.dumps({"spatialReference": {"wkid": 25832},
                                 "xmin": x - h, "ymin": y - h,
                                 "xmax": x + h, "ymax": y + h}),
        "returnGeometry": "false",
        "sr": 25832,
        "layers": layers or cfg["layers"],
        "imageDisplay": "744,678,96",
        "f": "json",
        "returnFieldName": "true",
    }
    defs = layer_defs or cfg.get("layer_defs")
    if defs:
        data["layerDefs"] = defs
    r = requests.post(url or cfg["url"], data=data, timeout=timeout, verify=VERIFY_SSL)
    r.raise_for_status()
    return r.json()

def identify_brw(lat, lon, **kw) -> dict:
    return identify(lat, lon, "boden", **kw)

# ---------- parsing / formatting ----------
def _blank(v):
    return v is None or str(v).strip() in ("", "null", "None")


def _first(attrs: dict, *keys):
    for k in keys:
        if not _blank(attrs.get(k)):
            return str(attrs[k]).strip()
    return None


def _num(v):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def fmt_eur(v) -> str:
    n = _num(v)
    if n is None:
        return "–"
    s = f"{n:,.0f}" if n == int(n) else f"{n:,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") + " €/m²"


def fmt_date(v) -> str:
    if _blank(v):
        return "–"
    s = str(v).strip()
    for fmt in ("%Y-%m-%d", "%Y%m%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(s[:10] if "-" in s else s, fmt).strftime("%d.%m.%Y")
        except ValueError:
            pass
    if s.isdigit() and len(s) >= 12:  # ArcGIS epoch milliseconds
        return datetime.utcfromtimestamp(int(s) / 1000).strftime("%d.%m.%Y")
    return s


ENTW = {"B": "Baureifes Land", "E": "Bauerwartungsland", "R": "Rohbauland",
        "LF": "Land-/forstwirtschaftl. Fläche", "SF": "Sonstige Fläche"}
NUTA = {"W": "Residential", "WR": "Residential (WR)", "WA": "Residential (WA)",
        "WB": "Residential (WB)", "M": "Mixed use", "MI": "Mixed use (MI)",
        "MD": "Mixed use (MD)", "MK": "Core area (MK)", "G": "Commercial",
        "GE": "Commercial (GE)", "GI": "Industrial (GI)", "LW": "Agricultural",
        "FW": "Forestry"}


def parse_brw(response: dict, geo: dict | None = None) -> list[dict]:
    """One dict per layer that carries a Bodenrichtwert."""
    out = []
    for res in response.get("results", []):
        a = res.get("attributes", {})
        if _blank(a.get("BRW")):
            continue
        entw = _first(a, "ENTW")
        nuta = _first(a, "NUTA")
        depth = _first(a, "TIEF")
        street = _first(a, "BEM") or (geo or {}).get("road")
        ortsteil = _first(a, "ORTST", "GEMA", "GEMARKUNG") or (geo or {}).get("suburb")
        plz_ort = " ".join(x for x in [(geo or {}).get("postcode"),
                                       _first(a, "GENA") or (geo or {}).get("city")] if x)
        location = ", ".join(x for x in [street, ortsteil, plz_ort] if x) or "–"
        out.append({
            "layerName": res.get("layerName"),
            "current_brw": fmt_eur(a.get("BRW")),
            "tax_brw": fmt_eur(a.get("HBRW")),
            "reference_date": fmt_date(_first(a, "STAG")),
            "land_category": NUTA.get(nuta, nuta or "–"),
            "development_status": ENTW.get(entw, entw or "–"),
            "reference_depth": f"{depth} m" if depth and _num(depth) else "–",
            "location": location,
            "raw": a,
        })
    return out

def _point(lat, lon):
    x, y = latlon_to_utm32(lat, lon)
    return x, y, json.dumps({"x": x, "y": y, "spatialReference": {"wkid": 25832}})


def _identify(cfg, lat, lon, layers, half_extent_m, tolerance, timeout):
    x, y, geom = _point(lat, lon)
    h = half_extent_m
    data = {
        "geometry": geom,
        "geometryType": "esriGeometryPoint",
        "tolerance": tolerance,
        "mapExtent": json.dumps({"spatialReference": {"wkid": 25832},
                                 "xmin": x - h, "ymin": y - h,
                                 "xmax": x + h, "ymax": y + h}),
        "returnGeometry": "false",
        "sr": 25832,
        "layers": layers or cfg["layers"],
        "imageDisplay": "744,678,96",
        "f": "json",
        "returnFieldName": "true",
    }
    r = requests.post(cfg["url"], data=data, timeout=timeout, verify=VERIFY_SSL)
    r.raise_for_status()
    return r.json()

def _query(cfg, lat, lon, layer_id, where, timeout):
    layer_id = layer_id if layer_id is not None else cfg.get("layer_id")
    if layer_id is None:
        raise ValueError("Set SERVICES['immo']['layer_id'] (the number in .../MapServer/<ID>/query).")
    _, _, geom = _point(lat, lon)
    data = {
        "f": "json",
        "where": where or cfg.get("where", "1=1"),
        "returnGeometry": "false",
        "spatialRel": "esriSpatialRelIntersects",
        "geometry": geom,
        "geometryType": "esriGeometryPoint",
        "inSR": 25832,
        "outFields": "*",
        "outSR": 25832,
    }
    r = requests.post(f'{cfg["url"]}/{layer_id}/query', data=data,
                      timeout=timeout, verify=VERIFY_SSL)
    r.raise_for_status()
    return r.json()


def identify(lat, lon, kind="boden", *, layers=None, layer_id=None, where=None,
             half_extent_m=5.15, tolerance=0, timeout=20) -> dict:
    """kind='boden' -> identify call; kind='immo' -> layer query call."""
    if kind not in SERVICES:
        raise ValueError(f"kind must be one of {list(SERVICES)}")
    cfg = SERVICES[kind]
    if cfg["mode"] == "identify":
        return _identify(cfg, lat, lon, layers, half_extent_m, tolerance, timeout)
    return _query(cfg, lat, lon, layer_id, where, timeout)


def identify_brw(lat, lon, **kw) -> dict:
    return identify(lat, lon, "boden", **kw)


def parse_generic(response: dict) -> list[dict]:
    """Works for both response shapes: identify 'results' and query 'features'."""
    rows = response.get("results") or response.get("features") or []
    out = []
    for item in rows:
        a = {k: str(v).strip() for k, v in item.get("attributes", {}).items()
             if not _blank(v) and k.lower() not in ("shape", "objectid")}
        if a:
            out.append({"layerId": item.get("layerId"),
                        "layerName": item.get("layerName"),
                        "attributes": a})
    return out

IMMO_LABELS: dict[str, str] = {
    # "IRW": "Immobilienrichtwert",
    # "STAG": "Reference date",
}

def parse_immo(response: dict) -> list[dict]:
    """One dict per immo result: layer name + ordered (label, value) rows."""
    out = []
    for hit in parse_generic(response):
        a = hit["attributes"]
        if IMMO_LABELS:
            rows = [(lbl, a[k]) for k, lbl in IMMO_LABELS.items() if k in a]
        else:
            rows = list(a.items())
        if rows:
            out.append({"layerName": hit["layerName"], "rows": rows, "raw": a})
    return out