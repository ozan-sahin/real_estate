import json
import math
import re
from datetime import datetime

import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

VERIFY_SSL = False  # set True once your certificate chain works

MAPSERVER = "https://www.gis.nrw.de/arcgis/rest/services/immobilien/"
NOMINATIM = "https://nominatim.openstreetmap.org/search"
HEADERS = {"User-Agent": "property-valuation-dashboard/1.0 (personal use)"}

SERVICES = {
    "boden": {
        "url": MAPSERVER + "boris_nw_bodenrichtwerte_current/MapServer/identify",
        "layers": "visible:21,18,15,12,9,6,3,0",
    },
    "immo": {
        "url": MAPSERVER + "boris_nw_immobilienrichtwerte_current/MapServer/identify",
        "layers": "all",       # replace with the value from your browser capture
        "layer_defs": None,    # e.g. "0:hist = 'false'"
    },
}

# raw field name -> label for the immo block. If non-empty, only these are shown.
IMMO_LABELS: dict[str, str] = {}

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


# ---------- geocoding ----------
def geocode(query: str) -> dict | None:
    query = query.strip()
    params = {"format": "jsonv2", "addressdetails": 1, "limit": 1, "countrycodes": "de"}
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


# ---------- identify (both services) ----------
def identify(lat, lon, kind="boden", *, layers=None, layer_defs=None, url=None,
             half_extent_m=5.15, tolerance=0, timeout=20) -> dict:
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
    try:
        result = r.json()
    except ValueError:
        raise requests.RequestException(f"Non-JSON response: {r.text[:200]}")
    if "error" in result:
        raise requests.RequestException(f"ArcGIS error: {result['error']}")
    return result


def identify_brw(lat, lon, **kw) -> dict:
    return identify(lat, lon, "boden", **kw)


# ---------- helpers ----------
def _blank(v):
    return v is None or str(v).strip() in ("", "null", "None")


def _first(attrs, *keys):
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
    if s.isdigit() and len(s) >= 12:
        return datetime.utcfromtimestamp(int(s) / 1000).strftime("%d.%m.%Y")
    return s


ENTW = {"B": "Baureifes Land", "E": "Bauerwartungsland", "R": "Rohbauland",
        "LF": "Land-/forstwirtschaftl. Fläche", "SF": "Sonstige Fläche"}
NUTA = {"W": "Residential", "WR": "Residential (WR)", "WA": "Residential (WA)",
        "WB": "Residential (WB)", "M": "Mixed use", "MI": "Mixed use (MI)",
        "MD": "Mixed use (MD)", "MK": "Core area (MK)", "G": "Commercial",
        "GE": "Commercial (GE)", "GI": "Industrial (GI)", "LW": "Agricultural",
        "FW": "Forestry"}


# ---------- parsers ----------
def parse_brw(response: dict, geo: dict | None = None) -> list[dict]:
    out = []
    for res in response.get("results", []):
        a = res.get("attributes", {})
        if _blank(a.get("BRW")):
            continue
        entw, nuta, depth = _first(a, "ENTW"), _first(a, "NUTA"), _first(a, "TIEF")
        street = _first(a, "BEM") or (geo or {}).get("road")
        ortsteil = _first(a, "ORTST", "GEMA", "GEMARKUNG") or (geo or {}).get("suburb")
        plz_ort = " ".join(x for x in [(geo or {}).get("postcode"),
                                       _first(a, "GENA") or (geo or {}).get("city")] if x)
        out.append({
            "layerName": res.get("layerName"),
            "current_brw": fmt_eur(a.get("BRW")),
            "tax_brw": fmt_eur(a.get("HBRW")),
            "reference_date": fmt_date(_first(a, "STAG")),
            "land_category": NUTA.get(nuta, nuta or "–"),
            "development_status": ENTW.get(entw, entw or "–"),
            "reference_depth": f"{depth} m" if depth and _num(depth) else "–",
            "location": ", ".join(x for x in [street, ortsteil, plz_ort] if x) or "–",
            "raw": a,
        })
    return out


def parse_generic(response: dict) -> list[dict]:
    out = []
    for res in response.get("results", []):
        a = {k: str(v).strip() for k, v in res.get("attributes", {}).items()
             if not _blank(v) and k.lower() not in ("shape", "objectid")}
        if a:
            out.append({"layerId": res.get("layerId"),
                        "layerName": res.get("layerName"),
                        "attributes": a})
    return out


def parse_immo(response: dict) -> list[dict]:
    out = []
    for hit in parse_generic(response):
        a = hit["attributes"]
        rows = ([(lbl, a[k]) for k, lbl in IMMO_LABELS.items() if k in a]
                if IMMO_LABELS else list(a.items()))
        if rows:
            out.append({"layerName": hit["layerName"], "rows": rows, "raw": a})
    return out
