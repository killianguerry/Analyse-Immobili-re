"""Enregistre le projet dans projet.json, sur la branche « donnees » du dépôt GitHub privé.

Une branche à part évite que l'application redémarre à chaque enregistrement.
"""
import base64
import json

import requests
import streamlit as st

DEPOT = "killianguerry/Analyse-Immobili-re"
BRANCHE = "donnees"
URL = f"https://api.github.com/repos/{DEPOT}"


def _entetes() -> dict | None:
    try:
        return {"Authorization": f"Bearer {st.secrets['github']['token']}", "Accept": "application/vnd.github+json"}
    except Exception:
        return None


def _lire(entetes: dict) -> tuple[dict | None, str | None]:
    """(projet, sha du fichier) ; (None, None) si rien n'a encore été enregistré."""
    r = requests.get(f"{URL}/contents/projet.json", headers=entetes, params={"ref": BRANCHE}, timeout=10)
    if r.status_code == 404:
        return None, None
    r.raise_for_status()
    return json.loads(base64.b64decode(r.json()["content"])), r.json()["sha"]


def charger() -> tuple[dict | None, str | None, str]:
    """(projet, sha, message d'erreur)"""
    entetes = _entetes()
    if not entetes:
        return None, None, ""
    try:
        return *_lire(entetes), ""
    except Exception as e:
        return None, None, f"Tes données enregistrées n'ont pas pu être lues ({e.__class__.__name__}). Recharge la page avant de modifier."


def possible() -> bool:
    return _entetes() is not None


def _creer_branche(entetes: dict) -> None:
    r = requests.get(f"{URL}/git/ref/heads/{BRANCHE}", headers=entetes, timeout=10)
    if r.status_code == 404:
        principal = requests.get(f"{URL}/git/ref/heads/main", headers=entetes, timeout=10)
        principal.raise_for_status()
        requests.post(f"{URL}/git/refs", headers=entetes, timeout=10,
                      json={"ref": f"refs/heads/{BRANCHE}", "sha": principal.json()["object"]["sha"]}).raise_for_status()


def enregistrer(projet: dict, sha: str | None) -> tuple[str | None, str]:
    """(nouveau sha, "") si c'est enregistré, sinon (None, explication). Rien n'est écrasé si un autre appareil a modifié."""
    entetes = _entetes()
    contenu = json.dumps(projet, ensure_ascii=False, indent=2).encode("utf-8")
    corps = {"message": "Projet enregistré depuis l'appli", "branch": BRANCHE, "content": base64.b64encode(contenu).decode()}
    if sha:
        corps["sha"] = sha
    try:
        depot = requests.get(URL, headers=entetes, timeout=10)
        depot.raise_for_status()
        if not depot.json().get("private"):
            return None, ("Rien n'a été enregistré : ton dépôt GitHub est public, tout le monde verrait tes chiffres. "
                          "Repasse-le en privé (GitHub → Settings → General → Change visibility), puis réessaie.")
        if not sha:
            _creer_branche(entetes)
        r = requests.put(f"{URL}/contents/projet.json", headers=entetes, json=corps, timeout=10)
        if r.status_code in (409, 422):
            return None, "Le projet a changé sur un autre appareil. Recharge la page, puis refais ta modification."
        r.raise_for_status()
        return r.json()["content"]["sha"], ""
    except requests.HTTPError as e:
        return None, f"GitHub a refusé (code {e.response.status_code}). Vérifie que le jeton donne accès à ce dépôt en écriture."
    except Exception as e:
        return None, f"Enregistrement impossible ({e.__class__.__name__}). Réessaie plus tard."
