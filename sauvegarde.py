"""Enregistre le projet dans chez-moi.json, dans un dépôt GitHub privé, à part du code qui est public.

Il faut deux secrets dans Streamlit : un jeton GitHub et un mot de passe. Sans les deux, l'application n'affiche
que des exemples : tes chiffres ne peuvent pas apparaître par oubli.
"""
import base64
import hmac
import json

import requests
import streamlit as st

DEPOT = "killianguerry/Donn-es-perso"
FICHIER = "chez-moi.json"
URL = f"https://api.github.com/repos/{DEPOT}"


def _secret(nom: str) -> str:
    try:
        return str(st.secrets["github"][nom]).strip()
    except Exception:
        return ""


def possible() -> bool:
    return bool(_secret("token") and _secret("mot_de_passe"))


def ce_qui_manque() -> str:
    return " et ".join(texte for nom, texte in (("token", "le jeton GitHub"), ("mot_de_passe", "le mot de passe")) if not _secret(nom))


def mot_de_passe_juste(essai: str) -> bool:
    return possible() and hmac.compare_digest(essai.strip().encode(), _secret("mot_de_passe").encode())


def _entetes() -> dict:
    return {"Authorization": f"Bearer {_secret('token')}", "Accept": "application/vnd.github+json"}


def charger() -> tuple[dict | None, str | None, str]:
    """(projet, sha du fichier, message d'erreur) ; (None, None, "") si rien n'a encore été enregistré."""
    if not possible():
        return None, None, ""
    try:
        r = requests.get(f"{URL}/contents/{FICHIER}", headers=_entetes(), timeout=10)
        if r.status_code == 404:
            # Fichier absent, ou jeton sans accès au dépôt : GitHub répond pareil
            if requests.get(URL, headers=_entetes(), timeout=10).status_code == 404:
                return None, None, f"Le jeton GitHub n'a pas accès au dépôt {DEPOT}. Vérifie « Repository access »."
            return None, None, ""
        if r.status_code == 401:
            return None, None, "Le jeton GitHub est faux ou expiré. Crées-en un nouveau (voir le README)."
        r.raise_for_status()
        return json.loads(base64.b64decode(r.json()["content"])), r.json()["sha"], ""
    except Exception as e:
        return None, None, f"Tes données enregistrées n'ont pas pu être lues ({e.__class__.__name__}). Recharge la page avant de modifier."


def enregistrer(projet: dict, sha: str | None) -> tuple[str | None, str]:
    """(nouveau sha, "") si c'est enregistré, sinon (None, explication). Rien n'est écrasé si un autre appareil a modifié."""
    entetes = _entetes()
    contenu = json.dumps(projet, ensure_ascii=False, indent=2).encode("utf-8")
    corps = {"message": "Projet enregistré depuis l'appli", "content": base64.b64encode(contenu).decode()}
    if sha:
        corps["sha"] = sha
    try:
        r = requests.put(f"{URL}/contents/{FICHIER}", headers=entetes, json=corps, timeout=10)
        if r.status_code in (409, 422):
            return None, "Le projet a changé sur un autre appareil. Recharge la page, puis refais ta modification."
        r.raise_for_status()
        return r.json()["content"]["sha"], ""
    except requests.HTTPError as e:
        return None, f"GitHub a refusé (code {e.response.status_code}). Vérifie que le jeton donne accès à ce dépôt en écriture."
    except Exception as e:
        return None, f"Enregistrement impossible ({e.__class__.__name__}). Réessaie plus tard."
