"""Le marché autour d'une ville : communes, ventes réelles, zones PTZ, adresses. Tout est public et gratuit.

- Communes et contours : geo.api.gouv.fr
- Ventes signées chez le notaire (DVF, 5 dernières années) : files.data.gouv.fr/geo-dvf
- Zones du PTZ (A, B1, B2, C) : ministère du Logement, data.gouv.fr
- Position d'une adresse et temps de trajet : data.geopf.fr (IGN), sans clé, 5 demandes par seconde au plus
"""
import io
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from math import asin, cos, radians, sin, sqrt
from urllib.parse import quote
import re
import time
import unicodedata

import pandas as pd
import requests
import streamlit as st

GEO = "https://geo.api.gouv.fr"
DVF = "https://files.data.gouv.fr/geo-dvf/latest/csv/{annee}/communes/{dep}/{code}.csv"
ZONES_ABC = "https://www.data.gouv.fr/api/1/datasets/r/13f7282b-8a25-43ab-9713-8bb4e476df55"
ADRESSES = "https://data.geopf.fr/geocodage/search"
TRAJETS = "https://data.geopf.fr/navigation/isochrone"
MODES = {"En voiture": "car", "À pied": "pedestrian"}
SANS_VENTES = ("57", "67", "68", "976")          # livre foncier local : absents de DVF
A_ARRONDISSEMENTS = {"75056", "69123", "13055"}  # Paris, Lyon, Marseille : ventes par arrondissement
VENTES_MIN = 5                                   # en dessous, pas de prix médian affiché
COMMUNES_MAX = 40                                # au-delà, le premier chargement serait trop long


def departement(code: str) -> str:
    return code[:3] if code.startswith("97") else code[:2]


def distance_km(lon1, lat1, lon2, lat2) -> float:
    a = sin(radians(lat2 - lat1) / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(radians(lon2 - lon1) / 2) ** 2
    return 12742 * asin(sqrt(a))


def _json(url: str, **params):
    r = requests.get(url, params=params, timeout=20)
    r.raise_for_status()
    return r.json()


def anneaux(forme: dict) -> list:
    """Tous les contours d'un polygone ou d'un groupe de polygones."""
    blocs = [forme["coordinates"]] if forme["type"] == "Polygon" else forme["coordinates"]
    return [anneau for bloc in blocs for anneau in bloc]


def dans(forme: dict, x: float, y: float) -> bool:
    """Le point est-il dans la forme ? (on compte les bords croisés en partant vers la droite)"""
    dedans = False
    for anneau in anneaux(forme):
        for (x1, y1), (x2, y2) in zip(anneau, anneau[1:] + anneau[:1]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                dedans = not dedans
    return dedans


def paliers(minutes: int) -> list[int]:
    """Durées à demander pour estimer le trajet de chaque commune : 20 donne 5, 10, 15, 20."""
    pas = 5 if minutes <= 30 else 10
    return [*range(pas, minutes, pas), minutes]


@st.cache_data(ttl="30d", show_spinner=False)
def zone_de_trajet(lon: float, lat: float, minutes: int, mode: str) -> dict:
    """Forme de tous les lieux d'où l'on rejoint ce point en `minutes`, sans les bouchons."""
    for essai in range(3):
        r = requests.get(TRAJETS, timeout=30, params=dict(
            resource="bdtopo-valhalla", point=f"{lon:.5f},{lat:.5f}", costType="time", costValue=minutes, timeUnit="minute",
            profile=MODES[mode], direction="arrival", geometryFormat="geojson"))
        if r.status_code != 429:
            break
        time.sleep(1 + essai)
    r.raise_for_status()
    return r.json()["geometry"]


@st.cache_data(ttl="30d", show_spinner=False)
def communes_accessibles(code: str, lon: float, lat: float, minutes: int, mode: str) -> tuple[list[dict], int, dict]:
    """(communes avec leur contour et leur temps de trajet, nombre total trouvé, forme de la zone).

    Le trajet est mesuré depuis la mairie de chaque commune. La commune du point de départ est toujours gardée.
    """
    durees = paliers(minutes)
    with ThreadPoolExecutor(2) as ex:                # doucement : 5 demandes par seconde au plus
        zones_t = list(ex.map(lambda m: zone_de_trajet(lon, lat, m, mode), durees))
    # Départements touchés : on en teste quelques points au bord de la zone
    bord = max(anneaux(zones_t[-1]), key=len)
    points = bord[::max(1, len(bord) // 12)]
    with ThreadPoolExecutor(6) as ex:
        voisins = ex.map(lambda q: _json(f"{GEO}/communes", lon=q[0], lat=q[1], fields="codeDepartement"), points)
        deps = {departement(code)} | {c["codeDepartement"] for v in voisins for c in v if c.get("codeDepartement")}
        listes = ex.map(lambda d: _json(f"{GEO}/communes", codeDepartement=d, fields="nom,code,centre,mairie,codesPostaux",
                                        type="commune-actuelle,arrondissement-municipal"), sorted(deps))
        toutes = [c for liste in listes for c in liste]
    proches = []
    for c in toutes:
        if c["code"] in A_ARRONDISSEMENTS:
            continue
        x, y = (c.get("mairie") or c["centre"])["coordinates"]
        duree = next((m for m, z in zip(durees, zones_t) if dans(z, x, y)), None)
        if c["code"] == code or duree:
            proches.append(dict(c, minutes=duree or durees[0], km=distance_km(lon, lat, x, y)))
    proches.sort(key=lambda c: (c["code"] != code, c["minutes"], c["km"]))
    gardees = proches[:COMMUNES_MAX]

    def contour(c):
        return _json(f"{GEO}/communes/{c['code']}", fields="contour").get("contour")
    with ThreadPoolExecutor(8) as ex:
        for c, forme in zip(gardees, ex.map(contour, gardees)):
            c["contour"] = forme
    return gardees, len(proches), zones_t[-1]


def nettoyer_ventes(brut: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par vente d'un seul logement : date, type, surface, pieces, prix, prix_m2, adresse, lon, lat."""
    vide = pd.DataFrame(columns=["date", "type", "surface", "pieces", "prix", "prix_m2", "adresse", "lon", "lat"])
    if brut.empty:
        return vide
    d = brut[brut["nature_mutation"] == "Vente"]
    # Une même vente est répétée pour chaque nature de terrain : on retire ces répétitions
    ignorer = {"nature_culture", "code_nature_culture", "nature_culture_speciale", "code_nature_culture_speciale", "surface_terrain"}
    d = d.drop_duplicates(subset=[c for c in d.columns if c not in ignorer])
    logement = d["type_local"].isin(["Appartement", "Maison"])
    commerce = d["type_local"].fillna("").str.startswith("Local industriel")
    n = logement.groupby(d["id_mutation"]).transform("sum")
    c = commerce.groupby(d["id_mutation"]).transform("sum")
    d = d[logement & (n == 1) & (c == 0)].copy()     # le prix d'un lot de plusieurs logements ne dit rien au m²
    for col in ("valeur_fonciere", "surface_reelle_bati", "nombre_pieces_principales", "longitude", "latitude"):
        d[col] = pd.to_numeric(d[col], errors="coerce")
    d = d[(d["surface_reelle_bati"] >= 9) & (d["valeur_fonciere"] > 0)]
    if d.empty:
        return vide
    numero = pd.to_numeric(d["adresse_numero"], errors="coerce").map(lambda x: f"{x:.0f} " if pd.notna(x) else "")
    v = pd.DataFrame({"date": pd.to_datetime(d["date_mutation"]), "type": d["type_local"],
                      "surface": d["surface_reelle_bati"], "pieces": d["nombre_pieces_principales"],
                      "prix": d["valeur_fonciere"], "prix_m2": d["valeur_fonciere"] / d["surface_reelle_bati"],
                      "adresse": numero + d["adresse_nom_voie"].fillna("").str.title(),
                      "lon": d["longitude"], "lat": d["latitude"]})
    return v[v["prix_m2"].between(300, 30_000)].reset_index(drop=True)


@st.cache_data(ttl="7d", show_spinner=False)
def ventes(code: str) -> pd.DataFrame:
    """Ventes des 24 derniers mois publiés dans une commune."""
    morceaux, an = [], date.today().year
    for annee in (an, an - 1, an - 2, an - 3):
        r = requests.get(DVF.format(annee=annee, dep=departement(code), code=code), timeout=30)
        if r.status_code == 404:                     # année pas encore publiée, ou aucune vente
            continue
        r.raise_for_status()
        morceaux.append(pd.read_csv(io.BytesIO(r.content), dtype=str))
        if len(morceaux) == 3:                       # assez pour couvrir 24 mois
            break
    v = nettoyer_ventes(pd.concat(morceaux) if morceaux else pd.DataFrame())
    return v[v["date"] > v["date"].max() - pd.DateOffset(months=24)] if len(v) else v


def ventes_de(codes: list[str]) -> dict[str, pd.DataFrame]:
    with ThreadPoolExecutor(12) as ex:
        return dict(zip(codes, ex.map(ventes, codes)))


def mediane(v: pd.DataFrame, type_bien: str, pieces: str = "Toutes") -> tuple[float | None, int]:
    """(prix médian au m², nombre de ventes) ; None s'il y a trop peu de ventes."""
    v = filtrer(v, type_bien, pieces)
    return (float(v["prix_m2"].median()) if len(v) >= VENTES_MIN else None), len(v)


def filtrer(v: pd.DataFrame, type_bien: str, pieces: str = "Toutes") -> pd.DataFrame:
    v = v[v["type"] == type_bien]
    if pieces == "5 et plus":
        return v[v["pieces"] >= 5]
    return v if pieces == "Toutes" else v[v["pieces"] == int(pieces)]


def lire_zones(contenu: bytes) -> dict[str, str]:
    """{code commune: zone PTZ}. Les colonnes sont reconnues à leur contenu, leurs noms changent d'une version à l'autre."""
    for codage in ("utf-8-sig", "latin-1"):
        try:
            t = pd.read_csv(io.BytesIO(contenu), sep=None, engine="python", dtype=str, encoding=codage)
            break
        except UnicodeDecodeError:
            continue
    noms = {"ABIS": "A bis / A", "A": "A bis / A", "B1": "B1", "B2": "B2", "C": "C"}
    propre = t.apply(lambda s: s.fillna("").str.strip())
    zone = max(propre, key=lambda c: propre[c].str.upper().str.replace(" ", "").isin(noms).mean())
    code = max(propre, key=lambda c: propre[c].str.fullmatch(r"(\d{2}|2[AB])\d{3}|\d{4}").mean()
               + ("insee" in c.lower() or "codgeo" in c.lower()))
    z = propre[zone].str.upper().str.replace(" ", "").map(noms)
    return {c.zfill(5): x for c, x in zip(propre[code], z) if isinstance(x, str)}


@st.cache_data(ttl="30d", show_spinner=False)
def zones() -> dict[str, str]:
    r = requests.get(ZONES_ABC, timeout=30)
    r.raise_for_status()
    return lire_zones(r.content)


def zone_de(code: str) -> str | None:
    """Zone PTZ d'une commune, ou None si la liste officielle ne répond pas."""
    try:
        z = zones()
    except Exception:
        return None
    parent = {"751": "75056", "693": "69123", "132": "13055"}.get(code[:3])
    return z.get(code) or z.get(parent)


@st.cache_data(ttl="30d", show_spinner=False)
def placer(adresse: str) -> dict | None:
    """{lon, lat, commune, code, adresse} pour une adresse, ou None si elle est introuvable."""
    trouves = _json(ADRESSES, q=adresse, limit=1).get("features", [])
    if not trouves or trouves[0]["properties"].get("score", 0) < 0.4:
        return None
    p = trouves[0]["properties"]
    lon, lat = trouves[0]["geometry"]["coordinates"]
    return dict(lon=lon, lat=lat, commune=p.get("city", ""), code=p.get("citycode", ""), adresse=p.get("label", adresse))


def liens_annonces(nom: str, code_postal: str, type_bien: str, prix_max: float) -> list[tuple[str, str]]:
    """Recherches déjà remplies (ville, type, budget) sur les sites d'annonces."""
    simple = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode().lower()
    simple = re.sub(r"[^a-z0-9]+", "-", simple).strip("-")
    prix = int(prix_max // 1000 * 1000)
    lbc = {"Maison": 1, "Appartement": 2}[type_bien]
    return [("Bien'ici", f"https://www.bienici.com/recherche/achat/{simple}-{code_postal}/{type_bien.lower()}?prix-max={prix}"),
            ("Leboncoin", f"https://www.leboncoin.fr/recherche?category=9&locations={quote(nom)}_{code_postal}"
                          f"&real_estate_type={lbc}&price=min-{prix}")]
