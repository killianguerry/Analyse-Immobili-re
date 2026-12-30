"""Le Chez-moi : préparer l'achat de ma résidence principale. Le fil rouge est la capacité d'emprunt.

Trois onglets (Capacité, Chercher, Décider) et une page « Mes chiffres » pour toutes les saisies.
Les calculs partent toujours de st.session_state : une saisie masquée garde donc sa valeur.
"""
import json
import time
from datetime import date
from html import escape
from math import log2

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import calculs as C
import marche as M
import regles as R
import sauvegarde as S

PAPIER, ENCRE, GRIS, FILET = "#FBF8F1", "#2B2B2B", "#6B665C", "#E6DFCF"
MARINE, OR, ORANGE, VERT, AMBRE, ROUGE = "#1F3A5F", "#C99A3B", "#C4672A", "#2E6B45", "#8A5A00", "#A8322A"

# Valeurs d'exemple : à remplacer dans l'application, jamais ici (rien de personnel dans le code)
DEFAUTS = dict(
    achat="Seul", revenus=2_500, primes=0, part_primes="0 %", credits=0, anciennete=3, debut_cdi=date(2026, 9, 1),
    date_achat=date(2029, 9, 1), rfr=25_000, foyer=1, primo=True, moins_35=True,
    livret_val=6_000, livret_mois=100, livret_ok=False, pea_val=8_000, pea_verse=7_000, pea_mois=100, pea_ok=True,
    pea_ouvert=date(2024, 1, 1), cto_val=2_000, cto_verse=2_000, cto_mois=50, cto_ok=True,
    crypto_val=0, crypto_verse=0, crypto_mois=0, crypto_ok=False, salariale_val=3_000, salariale_verse=2_500,
    salariale_mois=0, salariale_ok=True, r_sur=1.5, r_bourse=6.0, chute=30, choix="Prudent", mode_apport="Les frais",
    revenus2=2_200, credits2=0, rfr2=22_000, apport2=10_000, duree=25, taux=R.TAUX_MOYENS[25], assurance=0.15,
    ville="La Rochelle", minutes=20, mode_trajet="En voiture", type_carte="Appartement", pieces="Toutes", loyer=750, placement=5.0, hausse_prix=1.5,
    hausse_loyer=1.5, inflation=2.0, entretien=0.7, frais_vente=5.0, travaux_recup=70, etapes=[])
# (clé, nom, impôt sur les gains, aide). L'impôt du PEA dépend de son âge le jour de l'achat.
COMPTES = [("livret", "Livrets", 0, "Livret A, LDDS, LEP, PEL…"),
           ("pea", "PEA", None, "Avant 5 ans, un retrait ferme le plan."),
           ("cto", "Compte-titres", R.IMPOT_PLEIN, "Actions, ETF, or, espèces du compte."),
           ("crypto", "Crypto", R.IMPOT_PLEIN, ""),
           ("salariale", "Épargne salariale", R.IMPOT_PEA,
            "PEE, PER collectif : déblocable pour acheter sa résidence principale, à confirmer avec le gestionnaire. "
            "Versé : tes versements et ceux de l'employeur.")]
MODES_APPORT = ["Sans apport", "Les frais", "Maximum"]
BLEUS = [[0, "#CFE0F3"], [0.5, "#5E93CC"], [1, "#0F3D73"]]
BIENS_EXEMPLE = [
    dict(nom="T2 ancien", zone="B1", type="Appartement ancien", prix=160_000, travaux=0, surface=42, taxe_fonciere=1_000, charges=90),
    dict(nom="T3 à rénover", zone="B2", type="Appartement ancien", prix=105_000, travaux=40_000, surface=62, taxe_fonciere=1_100, charges=80),
    dict(nom="T2 neuf", zone="B1", type="Appartement neuf", prix=205_000, travaux=0, surface=43, taxe_fonciere=900, charges=80),
]
ETAPES = {
    "Dès maintenant": ["Fixer mon critère n° 1 : la ville, la surface ou le prix",
                       "Mettre l'apport nécessaire à l'abri au fil du temps",
                       "Garder une épargne de précaution, à part de l'apport"],
    "1 an avant": ["Avoir l'accord écrit de mon employeur : contrat, ancienneté, salaire",
                   "Avoir un revenu stable : les banques préfèrent un CDI, période d'essai terminée",
                   "Solder ou éviter les crédits à la consommation",
                   "Trois derniers relevés de compte sans découvert"],
    "6 mois avant": ["Voir ma banque et un courtier pour une simulation écrite",
                     "Vérifier mes droits au PTZ avec l'Adil (gratuit)",
                     "Demander si le département réduit les droits de mutation des primo-accédants"],
    "Pendant les visites": ["Lire le diagnostic énergie et chiffrer les travaux avec un devis",
                            "Lire les trois derniers procès-verbaux d'assemblée générale",
                            "Comparer le prix au m² avec les ventes réelles (site DVF, gratuit)",
                            "Revenir une deuxième fois, à une autre heure"],
    "Du compromis aux clés": ["Compromis avec condition suspensive de prêt",
                              "10 jours pour me rétracter après le compromis",
                              "Comparer l'assurance emprunteur hors de la banque",
                              "Offre de prêt : attendre 10 jours avant de l'accepter",
                              "Revisiter juste avant la signature chez le notaire"],
}

st.set_page_config(page_title="Le Chez-moi", page_icon="🔑", layout="centered")
st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,500;6..72,600&family=Inter:wght@400;500;600&display=swap');
html, body, .stApp, [data-testid="stMarkdownContainer"], button, input {{font-family: Inter, sans-serif;}}
.stApp {{background: {PAPIER}; color: {ENCRE};}}
/* la barre de Streamlit est transparente : sans ces lignes, elle prend les clics des boutons du haut */
[data-testid="stHeader"] {{background: transparent; pointer-events: none;}}
[data-testid="stHeader"] button, [data-testid="stHeader"] a {{pointer-events: auto;}}
.block-container {{padding-top: 3.75rem; max-width: 640px;}}
.serif {{font-family: Newsreader, Georgia, serif;}}
.marque {{font-size: 22px; font-weight: 600; letter-spacing: -0.01em; line-height: 44px;}}
.petit {{color: {GRIS}; font-size: 14px;}}
.gros {{font-family: Newsreader, Georgia, serif; font-size: 58px; line-height: 1.1; letter-spacing: -0.02em; white-space: nowrap;}}
.moyen {{font-family: Newsreader, Georgia, serif; font-size: 38px; line-height: 1.15; letter-spacing: -0.01em;}}
.cases {{display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); border-top: 1px solid {ENCRE}; border-bottom: 1px solid {ENCRE}; margin: 14px 0 18px;}}
.cases > div {{padding: 12px 6px 12px 12px; border-right: 1px solid {FILET};}}
.cases > div:first-child {{padding-left: 0;}}
.cases > div:last-child {{border-right: none;}}
.cases span {{display: block; font-size: 12px; color: {GRIS};}}
.cases b {{font-family: Newsreader, Georgia, serif; font-size: 23px; font-weight: 400; white-space: nowrap;}}
.section {{display: flex; align-items: baseline; gap: 10px; margin: 26px 0 4px;}}
.section i {{font-family: Newsreader, Georgia, serif; font-size: 14px; font-style: normal; color: #8A6420;}}
.section b {{font-family: Newsreader, Georgia, serif; font-size: 26px; font-weight: 500; line-height: 1.2;}}
.barre {{display: flex; gap: 2px; height: 44px; margin: 6px 0 10px;}}
.legende {{display: flex; justify-content: space-between; font-size: 14px; margin-bottom: 6px;}}
.legende span::before {{content: ""; display: inline-block; width: 10px; height: 10px; margin-right: 7px; background: var(--c);}}
.legende .nu::before {{display: none;}}
.curseur {{display: grid; grid-template-columns: 1fr auto; font-size: 14px; cursor: pointer;}}
.curseur b {{font-weight: 600; color: {MARINE}; font-variant-numeric: tabular-nums;}}
.curseur input {{grid-column: 1 / -1; width: 100%; height: 44px; margin: 0; background: transparent; appearance: none; -webkit-appearance: none; cursor: grab; touch-action: pan-y;}}
.curseur input::-webkit-slider-runnable-track {{height: 4px; border-radius: 2px; background: linear-gradient(to right, {MARINE} var(--rempli, 0%), {FILET} var(--rempli, 0%));}}
.curseur input::-moz-range-track {{height: 4px; border-radius: 2px; background: linear-gradient(to right, {MARINE} var(--rempli, 0%), {FILET} var(--rempli, 0%));}}
.curseur input::-webkit-slider-thumb {{-webkit-appearance: none; width: 24px; height: 24px; margin-top: -10px; border-radius: 50%; background: {MARINE}; border: none;}}
.curseur input::-moz-range-thumb {{width: 24px; height: 24px; border-radius: 50%; background: {MARINE}; border: none;}}
.curseur input:focus-visible {{outline: 2px solid {OR}; outline-offset: 2px; border-radius: 6px;}}
.point {{display: flex; gap: 12px; padding: 9px 0; border-bottom: 1px solid {FILET}; font-size: 14.5px;}}
.point > span {{font-size: 17px; width: 16px; text-align: center;}}
.st-key-entete {{flex-wrap: nowrap;}}
.st-key-entete > :first-child {{flex: 1 1 0; min-width: 0;}}
.st-key-entete [data-testid="stMarkdownContainer"] {{margin-bottom: 0;}}
.st-key-entete button {{white-space: nowrap;}}
.stApp button[kind="tertiary"] {{min-height: 44px; color: {MARINE}; font-weight: 500;}}
[data-testid="stExpander"] details {{border: none; border-top: 1px solid {FILET}; border-radius: 0; background: transparent;}}
[data-testid="stExpander"] summary {{padding-left: 0; min-height: 44px; font-weight: 500;}}
[data-testid="stExpanderDetails"] {{padding-left: 0; padding-right: 0;}}
.stApp table.t {{width: 100%; border-collapse: collapse; font-size: 14px; font-variant-numeric: tabular-nums; margin: 4px 0 12px;}}
.stApp .t th, .stApp .t td {{padding: 9px 0 9px 8px; border: none; border-bottom: 1px solid {FILET}; text-align: right; font-weight: 400;}}
.stApp .t th:first-child, .stApp .t td:first-child {{text-align: left; padding-left: 0;}}
.stApp .t thead th {{color: {GRIS}; font-size: 12px; border-bottom: 1px solid {ENCRE}; vertical-align: bottom;}}
.stApp .t tbody tr:last-child td {{border-bottom: none;}}
</style>""", unsafe_allow_html=True)


# ---------------------------------------------------------------- Affichage
def html(texte: str) -> None:
    st.markdown(texte, unsafe_allow_html=True)


def euros(x: float) -> str:
    return f"{x:,.0f}".replace(",", "\u202f").replace("-", "−") + "\u00a0€"


def environ(x: float) -> str:
    """Arrondi au millier : une capacité d'emprunt n'est pas connue à l'euro près."""
    return euros(round(x, -3))


def pct(x: float) -> str:
    return f"{x * 100:.0f}\u00a0%"


def section(numero: str, titre: str) -> None:
    html(f'<div class="section"><i>{numero}.</i><b>{titre}</b></div>')


def tableau(entetes: list, lignes: list) -> None:
    html('<table class="t"><thead><tr>' + "".join(f"<th>{e}</th>" for e in entetes) + "</tr></thead><tbody>"
         + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>" for l in lignes) + "</tbody></table>")


def verdict_effort(effort: float) -> str:
    couleur, signe = (VERT, "✓") if effort <= 0.33 else (AMBRE, "≈") if effort <= R.EFFORT_MAX + 0.0005 else (ROUGE, "✕")
    return f'<span style="color:{couleur}">{signe} {pct(effort)}</span>'


def courbes(x: list, series: list, titre_x: str) -> None:
    """series : [(nom, valeurs, couleur)], nommées au bout de chaque ligne et dans la légende."""
    fig = go.Figure()
    for nom, y, couleur in series:
        fig.add_scatter(x=x, y=y, name=nom, mode="lines", line=dict(color=couleur, width=2.5),
                        customdata=[euros(v) for v in y], hovertemplate="%{customdata}")
    fig.update_layout(height=300, margin=dict(l=0, r=8, t=8, b=0), paper_bgcolor=PAPIER, plot_bgcolor=PAPIER,
                      hovermode="x unified", font=dict(family="Inter, sans-serif", color=ENCRE, size=13),
                      separators=", ", legend=dict(orientation="h", y=1.14, x=0), dragmode=False)
    fig.update_xaxes(title=titre_x, showgrid=False, fixedrange=True)
    fig.update_yaxes(gridcolor=FILET, zerolinecolor=GRIS, tickformat=",.0f", ticksuffix=" €", fixedrange=True)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def trajet(c: dict) -> str:
    return f"≤\u00a0{c['minutes']}\u00a0min"


def carte(autour: list, prix: dict, vendues, epingles: list, lieu: dict, zone: dict) -> None:
    """Communes colorées selon le prix médian au m², ventes une par une si `vendues`, annonces en orange. Le trait entoure la zone de trajet."""
    connus = [p for p, _ in prix.values() if p]
    bornes = dict(cmin=min(connus), cmax=max(connus)) if connus else {}
    barre_prix = dict(title=dict(text="€ / m²", side="top"), orientation="h", x=0.5, y=0, yanchor="top", thickness=8, len=0.8, outlinewidth=0,
                      tickformat=",.0f")
    fig = go.Figure()
    formes = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "id": c["code"], "properties": {}, "geometry": c["contour"]} for c in autour if c["contour"]]}
    if vendues is None:
        c_ok = [c for c in autour if prix[c["code"]][0]]
        fig.add_choroplethmap(geojson=formes, locations=[c["code"] for c in c_ok], z=[prix[c["code"]][0] for c in c_ok],
                              zmin=bornes.get("cmin"), zmax=bornes.get("cmax"), colorscale=BLEUS, colorbar=barre_prix,
                              marker=dict(opacity=0.72, line=dict(color="#FFFFFF", width=1.5)),
                              text=[f"<b>{escape(c['nom'])}</b><br>{euros(prix[c['code']][0])} / m²<br>{prix[c['code']][1]} ventes<br>"
                                    f"Mon budget : {budget['prix'] / prix[c['code']][0]:.0f} m²<br>{trajet(c)}" for c in c_ok],
                              hovertemplate="%{text}<extra></extra>")
    else:
        bas, haut = vendues["prix_m2"].quantile([0.05, 0.95]) if len(vendues) else (0, 1)
        fig.add_scattermap(lon=vendues["lon"], lat=vendues["lat"], mode="markers",
                           marker=dict(size=9, color=vendues["prix_m2"], colorscale=BLEUS, cmin=bas, cmax=haut, opacity=0.85,
                                       colorbar=barre_prix, showscale=True),
                           text=[f"<b>{escape(v.adresse)}</b><br>{euros(v.prix_m2)} / m²<br>{euros(v.prix)}, {v.surface:.0f} m²<br>"
                                 f"vendu en {v.date:%m/%Y}" for v in vendues.itertuples()],
                           hovertemplate="%{text}<extra></extra>")
    for anneau in M.anneaux(zone):
        fig.add_scattermap(lon=[q[0] for q in anneau], lat=[q[1] for q in anneau], mode="lines", line=dict(color=OR, width=2), hoverinfo="skip")
    fig.add_scattermap(lon=[lieu["lon"]], lat=[lieu["lat"]], mode="markers", marker=dict(size=11, color=ENCRE), text=[escape(lieu["adresse"])],
                       hovertemplate="%{text}<extra></extra>")
    if epingles:
        lon, lat = [b["lon"] for b in epingles], [b["lat"] for b in epingles]
        fig.add_scattermap(lon=lon, lat=lat, mode="markers", marker=dict(size=21, color="#FFFFFF"), hoverinfo="skip")
        fig.add_scattermap(lon=lon, lat=lat, mode="markers", marker=dict(size=15, color=ORANGE),
                           text=[f"<b>{escape(b['nom'])}</b><br>{euros(b['prix'])}, {b['surface']} m²<br>"
                                 f"{euros(b['prix'] / b['surface'])} / m²" for b in epingles],
                           hovertemplate="%{text}<extra></extra>")
    portee = max(M.distance_km(lieu["lon"], lieu["lat"], *q) for anneau in M.anneaux(zone) for q in anneau)
    zoom = min(13, max(7, 9.5 - log2(max(portee, 0.5) / 11)))
    fig.update_layout(height=430, margin=dict(l=0, r=0, t=0, b=44), paper_bgcolor=PAPIER, showlegend=False, separators=", ",
                      font=dict(family="Inter, sans-serif", color=ENCRE, size=12),
                      map=dict(style=FOND_CARTE, center=dict(lon=lieu["lon"], lat=lieu["lat"]), zoom=zoom))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "scrollZoom": True})


FOND_CARTE = "carto-positron"


# ---------------------------------------------------------------- Données
def etat() -> dict:
    """Tout ce qui est enregistré : les réponses et les biens."""
    def simple(v):
        return v.isoformat() if isinstance(v, date) else v
    return {"reponses": {k: simple(st.session_state[k]) for k in DEFAUTS}, "biens": st.session_state.biens}


def copie(x):
    return json.loads(json.dumps(x))


if S.possible() and not st.session_state.get("ouvert"):
    html('<div class="serif marque">Le Chez-moi</div>')
    with st.form("entree", border=False):
        essai = st.text_input("Mot de passe", type="password")
        if st.form_submit_button("Ouvrir", type="primary"):
            if S.mot_de_passe_juste(essai):
                st.session_state.ouvert = True
                st.rerun()
            time.sleep(1)                    # ralentit ceux qui essaieraient plein de mots de passe
            st.error("Ce n'est pas le bon mot de passe.")
    st.stop()

if "biens" not in st.session_state:
    projet, st.session_state.sha, st.session_state.erreur = S.charger()
    projet = projet or {}
    st.session_state.update({k: date.fromisoformat(v) if isinstance(DEFAUTS[k], date) else v
                             for k, v in projet.get("reponses", {}).items() if k in DEFAUTS})
    st.session_state.biens = projet.get("biens") or [dict(b, id=i) for i, b in enumerate(BIENS_EXEMPLE)]
    for b in st.session_state.biens:
        b.setdefault("lien", "")
for cle, valeur in DEFAUTS.items():          # garde aussi les réponses des champs masqués
    st.session_state[cle] = st.session_state.get(cle, valeur)
st.session_state.setdefault("enregistre", copie(etat()))


def changer_achat():
    st.session_state.foyer = 2 if st.session_state.achat == "À deux" else 1


def changer_duree():
    st.session_state.taux = R.TAUX_MOYENS[st.session_state.duree]


E = st.session_state


def calculer_comptes() -> list[dict]:
    """Chaque compte projeté à la date d'achat, net d'impôt, si tout va bien et si la bourse chute."""
    resultat = []
    for cle, nom, impot, _ in COMPTES:
        if cle == "pea":
            impot = R.IMPOT_PEA if pea_5_ans else R.IMPOT_PLEIN
        val, par_mois = E[f"{cle}_val"], E[f"{cle}_mois"]
        verse = (E[f"{cle}_verse"] if cle != "livret" else 0) + par_mois * mois
        rendement = {"livret": E.r_sur, "pea": E.r_bourse, "cto": E.r_bourse}.get(cle, 0)
        baisse = {"livret": 0, "crypto": 2}.get(cle, 1) * E.chute / 100
        fin = C.projeter(val, par_mois, rendement, mois)
        resultat.append(dict(cle=cle, nom=nom, val=val, ok=E[f"{cle}_ok"], normal=C.net_impot(fin, verse, impot),
                             prudent=C.net_impot(fin * (1 - baisse), verse, impot)))
    return resultat


def avec_apport(p: dict, mode: str, disponible: float) -> dict:
    """Le profil avec l'apport correspondant au choix."""
    frais = C.frais_achat(C.prix_max(dict(p, apport=0))["emprunt"])
    return dict(p, apport={"Sans apport": 0.0, "Les frais": min(frais, disponible)}.get(mode, disponible))


a_deux = E.achat == "À deux"
mois = max(0, (E.date_achat.year - date.today().year) * 12 + E.date_achat.month - date.today().month)
pea_5_ans = (E.date_achat.year - 5, E.date_achat.month, E.date_achat.day) >= (
    E.pea_ouvert.year, E.pea_ouvert.month, E.pea_ouvert.day)
comptes = calculer_comptes()
cas = "prudent" if E.choix == "Prudent" else "normal"
epargne, dispo = sum(c[cas] for c in comptes), sum(c[cas] for c in comptes if c["ok"])
part_primes = int(E.part_primes.split()[0]) / 100
profil_seul = dict(revenus=E.revenus + E.primes / 12 * part_primes, credits=E.credits, rfr=E.rfr, foyer=E.foyer, primo=E.primo,
                   moins_35=E.moins_35, taux=E.taux, duree=E.duree, assurance=E.assurance)
profil, dispo_seul = profil_seul, dispo
if a_deux:
    epargne, dispo = epargne + E.apport2, dispo + E.apport2
    profil = dict(profil_seul, revenus=profil_seul["revenus"] + E.revenus2, credits=E.credits + E.credits2, rfr=E.rfr + E.rfr2)
profil = avec_apport(profil, E.mode_apport, dispo)
apport = profil["apport"]
budget = C.prix_max(profil)
reste = profil["revenus"] - profil["credits"] - budget["mensualite"]
je = "Nous pouvons" if a_deux else "Je peux"


# ---------------------------------------------------------------- Mes chiffres
def page_chiffres() -> None:
    html('<div class="moyen">Mes chiffres</div>')
    st.segmented_control("J'achète", ["Seul", "À deux"], key="achat", required=True, on_change=changer_achat)
    st.date_input("Date d'achat prévue", min_value=date.today(), format="DD/MM/YYYY", key="date_achat")

    section("I", "Mes revenus")
    st.number_input("Salaire net par mois, 13e mois lissé (€)", 0, step=50, key="revenus", help="Avant impôt.")
    with st.expander("Primes et crédits"):
        st.number_input("Primes nettes par an (€)", 0, step=100, key="primes", help="Hors 13e mois et intéressement.")
        st.segmented_control("Part des primes que la banque retient", ["0 %", "50 %", "100 %"], key="part_primes", required=True,
                             help="Au cas par cas, selon leur régularité. 0 % est le plus prudent.")
        st.number_input("Crédits en cours, par mois (€)", 0, step=20, key="credits")
    with st.expander("Mon contrat"):
        st.date_input("Début ou reprise de mon CDI", format="DD/MM/YYYY", key="debut_cdi")
        st.number_input("Ancienneté reconnue à cette date (années)", 0, 40, key="anciennete")
    if a_deux:
        with st.expander("L'autre personne", expanded=True):
            st.number_input("Ses revenus nets par mois, avant impôt (€)", 0, step=50, key="revenus2")
            st.number_input("Ses crédits par mois (€)", 0, step=20, key="credits2")
            st.number_input("Son apport le jour de l'achat (€)", 0, step=500, key="apport2")
            st.number_input("Son revenu fiscal de référence (€)", 0, step=500, key="rfr2")

    section("II", "Mon épargne")
    st.caption("Ouvre un compte pour le modifier, ou pour choisir s'il peut servir à l'achat.")
    for cle, nom, _, aide in COMPTES:
        val, ok = E[f"{cle}_val"], E[f"{cle}_ok"]
        with st.expander(f"{nom} : {euros(val)}{', pour acheter' if ok and val else ', gardé' if val else ''}"):
            st.checkbox("Peut servir à l'achat", key=f"{cle}_ok")
            a, b = st.columns(2)
            a.number_input("Valeur aujourd'hui (€)", 0, step=100, key=f"{cle}_val", help=aide or None)
            b.number_input("Ajouté chaque mois (€)", 0, step=10, key=f"{cle}_mois")
            if cle != "livret":
                a.number_input("Total versé (€)", 0, step=100, key=f"{cle}_verse", help="Sert à calculer les gains, donc l'impôt.")
            if cle == "pea":
                b.date_input("Ouvert le", min_value=date(1992, 1, 1), format="DD/MM/YYYY", key="pea_ouvert")
    st.segmented_control("Estimation à retenir", ["Prudent", "Si tout va bien"], key="choix", required=True,
                         help=f"Prudent : la bourse perd {E.chute} % juste avant l'achat.")
    html(f'<div class="petit">Disponible pour acheter en {E.date_achat:%m/%Y}, impôt déduit</div>'
         f'<div class="moyen">{euros(dispo)}</div>')
    with st.expander("Détail et hypothèses"):
        tableau(["Net d'impôt", "Si tout va bien", f"Bourse à −{E.chute} %"],
                [[c["nom"] + ("" if c["ok"] else " (gardé)"), euros(c["normal"]), euros(c["prudent"])] for c in comptes if c["val"]])
        a, b = st.columns(2)
        a.number_input("Livrets (% par an)", 0.0, 10.0, step=0.1, key="r_sur")
        b.number_input("PEA et compte-titres (% par an)", 0.0, 15.0, step=0.5, key="r_bourse")
        st.slider("Chute de la bourse juste avant l'achat (%)", 0, 50, step=5, key="chute",
                  help="La crypto perd le double. Crypto et épargne salariale sont supposées stables avant la chute.")

    section("III", "Le prêt")
    a, b = st.columns(2)
    a.selectbox("Durée (années)", [15, 20, 25], key="duree", on_change=changer_duree)
    b.number_input("Taux (%)", 0.0, 12.0, step=0.05, key="taux", help="Moyenne de décembre 2026, hors assurance.")
    with st.expander("Assurance et prêt à taux zéro"):
        st.number_input("Assurance (%)", 0.0, 1.0, step=0.01, key="assurance", help="Par an, sur le montant emprunté.")
        st.number_input("Mon revenu fiscal de référence (€)", 0, step=500, key="rfr",
                        help=f"Celui de {E.date_achat.year - 2} pour un achat en {E.date_achat.year}.")
        st.number_input("Personnes dans le logement", 1, 8, key="foyer")
        st.checkbox("Aucun acheteur n'a été propriétaire de son logement ces 2 dernières années", key="primo")
        st.checkbox("Tous les acheteurs auront moins de 35 ans", key="moins_35")


# ---------------------------------------------------------------- Capacité
def points_du_dossier() -> list[tuple[str, str, str]]:
    """[(état, titre, explication)] : ce que la banque regardera."""
    paies = (E.date_achat.year - E.debut_cdi.year) * 12 + E.date_achat.month - E.debut_cdi.month
    frais, garde, adultes = C.frais_achat(budget["emprunt"]), epargne - apport, 2 if a_deux else 1
    mensualite = budget["mensualite"]
    if paies >= 3:
        cdi = f"{paies} fiches de paie avant l'achat, {E.anciennete} an{'s' if E.anciennete > 1 else ''} d'ancienneté au départ"
    else:
        cdi = "Moins de 3 fiches de paie au nouveau salaire : décale l'achat"
    perdu = C.prix_max(dict(profil, credits=0))["emprunt"] - budget["emprunt"]
    couvre = apport >= frais * 0.98
    return [
        ("ok" if paies >= 3 and E.anciennete >= 1 else "moyen" if paies >= 3 else "non", "CDI", cdi),
        ("ok" if not profil["credits"] else "moyen", "Crédits en cours",
         "Aucun" if not profil["credits"] else f"{euros(profil['credits'])} par mois, soit {environ(perdu)} de prêt en moins"),
        ("ok" if reste >= 1_000 * adultes else "moyen" if reste >= 800 * adultes else "non", "Reste pour vivre",
         f"{euros(reste)}, les banques demandent souvent 800 à 1 000 € par adulte"),
        ("ok" if couvre else "moyen", "Apport",
         "Il couvre les frais" if couvre else "Prêt sans apport : accordé au cas par cas" if not apport
         else f"Il manque {euros(round(frais - apport, -2))} pour couvrir les frais"),
        ("ok" if garde >= 6 * mensualite else "moyen" if garde >= 3 * mensualite else "non", "Épargne après l'achat",
         f"{euros(garde)}, soit {garde / mensualite if mensualite else 0:.0f} mensualités"),
    ]


# Streamlit ne recalcule qu'au lâcher d'un curseur. Ici, Python prépare le résultat de chaque salaire et le navigateur
# affiche le bon pendant le glissement ; au lâcher, le salaire choisi revient à Python pour le reste de la page.
bloc_capacite = st.components.v2.component("bloc_capacite", isolate_styles=False, html=f"""
<div class="petit" style="margin-top:14px" data-v="titre"></div><div class="gros" data-v="prix" aria-live="polite"></div>
<div class="cases"><div><span>Prêt</span><b data-v="pret"></b></div><div><span>Par mois</span><b data-v="mensualite"></b></div>
<div><span>Pour vivre</span><b data-v="reste"></b></div></div>
<label class="curseur"><span>Mon salaire net</span><b data-v="salaire"></b><input type="range" step="50"></label>
<p data-v="seul" style="margin:8px 0 0"></p>
<div class="section"><i>I.</i><b>D'où vient l'argent</b></div>
<div class="barre"><div data-barre style="background:{OR}"></div><div style="flex:1;background:{MARINE}"></div></div>
<div class="legende"><span style="--c:{OR}">Apport <span data-v="apport" class="nu"></span></span>
<span style="--c:{MARINE}">Prêt <span data-v="pret2" class="nu"></span></span></div>
""", js="""
export default function ({ data, parentElement, setTriggerValue }) {
  const curseur = parentElement.querySelector('input');
  const barre = parentElement.querySelector('[data-barre]');
  const afficher = (salaire) => {
    const ligne = data.lignes[salaire];
    if (!ligne) return;
    parentElement.querySelectorAll('[data-v]').forEach((e) => { e.textContent = ligne[e.dataset.v] ?? ''; });
    barre.style.width = ligne.part + '%';
    barre.style.display = ligne.part ? 'block' : 'none';
    const rempli = (curseur.value - curseur.min) / (curseur.max - curseur.min) * 100;
    curseur.style.setProperty('--rempli', rempli + '%');
  };
  curseur.min = data.min;
  curseur.max = data.max;
  curseur.value = data.salaire;
  afficher(data.salaire);
  curseur.oninput = () => afficher(curseur.value);
  curseur.onchange = () => setTriggerValue('salaire', Number(curseur.value));
}
""")


def ligne_capacite(salaire: float) -> dict:
    """Ce qu'affiche le haut de l'onglet pour un salaire donné."""
    seul = avec_apport(dict(profil_seul, revenus=profil_seul["revenus"] - E.revenus + salaire), E.mode_apport, dispo_seul)
    p = avec_apport(dict(profil, revenus=profil["revenus"] - E.revenus + salaire), E.mode_apport, dispo)
    m = C.prix_max(p)
    total = p["apport"] + m["emprunt"]
    return {"titre": f"{je} acheter jusqu'à", "prix": environ(m["prix"]), "pret": environ(m["emprunt"]), "pret2": environ(m["emprunt"]),
            "mensualite": euros(m["mensualite"]), "reste": euros(p["revenus"] - p["credits"] - m["mensualite"]),
            "salaire": euros(salaire), "apport": environ(p["apport"]), "part": round(p["apport"] / total * 100, 1) if total else 0,
            "seul": f"Seul, je pourrais acheter jusqu'à {environ(C.prix_max(seul)['prix'])}." if a_deux else ""}


def salaire_choisi() -> None:
    if E.curseur.salaire:
        E.revenus = int(E.curseur.salaire)


def onglet_capacite() -> None:
    bas, haut = min(1_500, E.revenus // 50 * 50), max(4_000, -(-E.revenus // 50) * 50)
    bloc_capacite(key="curseur", on_salaire_change=salaire_choisi,
                  data={"min": bas, "max": haut, "salaire": E.revenus,
                        "lignes": {str(x): ligne_capacite(x) for x in {*range(bas, haut + 1, 50), E.revenus}}})
    st.segmented_control("Mon apport", MODES_APPORT, key="mode_apport", required=True, label_visibility="collapsed", width="stretch")
    st.caption({"Sans apport": "Le prêt paie tout, frais compris.",
                "Les frais": "L'apport paie le notaire et la garantie, le prêt paie le logement.",
                "Maximum": "Toute l'épargne que tu as choisi d'utiliser."}[E.mode_apport])

    section("II", "Mon dossier")
    points = points_du_dossier()
    faibles = [p for p in points if p[0] != "ok"]
    if faibles:
        bons = len(points) - len(faibles)
        html(f'<p style="font-size:16px;line-height:1.5;margin:4px 0 8px">{bons} point{"s" if bons > 1 else ""} sur {len(points)} '
             f'{"sont bons" if bons > 1 else "est bon"}. À surveiller : '
             + " ; ".join(f'<span style="color:{AMBRE if e == "moyen" else ROUGE};font-weight:500">{nom.lower() if nom != "CDI" else nom}</span>, '
                          f'{texte[0].lower() + texte[1:]}' for e, nom, texte in faibles) + ".</p>")
    else:
        html('<p style="font-size:16px;margin:4px 0 8px">Tous les points que regarde la banque sont bons.</p>')
    if E.pea_ok and E.pea_val and not pea_5_ans:
        st.markdown("Ton PEA aura moins de 5 ans : un retrait le fermerait, avec 31,4 % d'impôt sur les gains.")
    with st.expander("Voir les cinq points"):
        signes = {"ok": (VERT, "✓"), "moyen": (AMBRE, "≈"), "non": (ROUGE, "✕")}
        html("".join(f'<div class="point"><span style="color:{signes[e][0]}">{signes[e][1]}</span><div><b>{nom}</b><br>{texte}</div></div>'
                     for e, nom, texte in points))

    section("III", "Et si…")
    with st.expander("Je change d'apport"):
        lignes = []
        for nom in MODES_APPORT:
            p = avec_apport(profil, nom, dispo)
            lignes.append([nom, euros(p["apport"]), environ(C.prix_max(p)["prix"]), euros(epargne - p["apport"])])
        tableau(["", "Apport", "Bien jusqu'à", "Épargne gardée"], lignes)
    with st.expander("Le taux ou la durée change"):
        tableau(["Taux"] + [f"{d} ans" for d in (15, 20, 25)],
                [[f"{t:.2f} %".replace(".", ",")] + [environ(C.prix_max(profil, max(t, 0), d)["prix"]) for d in (15, 20, 25)]
                 for t in (E.taux - 0.5, E.taux, E.taux + 0.5, E.taux + 1)])
        st.caption("Prix maximal du bien. Les banques limitent à 35 % des revenus, assurance comprise, sur 25 ans.")
    if E.primes:
        with st.expander("La banque compte mes primes"):
            base = profil["revenus"] - E.primes / 12 * part_primes
            cas_primes = [(x, C.prix_max(dict(profil, revenus=base + E.primes / 12 * x / 100))) for x in (0, 50, 100)]
            tableau(["Part retenue", "Prêt", "Bien jusqu'à"], [[f"{x} %", environ(m["emprunt"]), environ(m["prix"])] for x, m in cas_primes])
    with st.expander("Je reste investi au lieu de mettre plus d'apport"):
        st.markdown(f"Gagnant si la bourse rapporte plus de **{C.rendement_equilibre(profil):.1f}\u00a0% par an**.".replace(".", ",", 1))
        tableau(["Rendement de la bourse", f"Gain ou perte en {E.duree} ans"],
                [[f"{x} %", euros(C.rester_investi(10_000, profil, x))] for x in (3, 4, 5, 6, 7)])
        st.caption("Pour 10 000 € laissés dans un PEA, après prélèvements sociaux.")


def rappel() -> None:
    """Le fil rouge, en une ligne, sur les autres onglets."""
    html(f'<div class="petit" style="margin-top:10px">{je} acheter jusqu\'à <b style="color:{ENCRE}">{environ(budget["prix"])}</b>, '
         f'à {euros(budget["mensualite"])} par mois.</div>')


# ---------------------------------------------------------------- Chercher
def le_marche() -> None:
    section("I", "Le marché")
    a, b = st.columns(2)
    depart = a.text_input("Près de (ville ou adresse)", key="ville", help="Par exemple l'adresse de ton travail.").strip()
    b.segmented_control("Type", ["Appartement", "Maison"], key="type_carte", required=True)
    with st.expander("Affiner"):
        st.slider("Minutes de trajet", 5, 60, step=5, key="minutes")
        st.segmented_control("Trajet", list(M.MODES), key="mode_trajet", required=True, label_visibility="collapsed")
        st.selectbox("Pièces", ["Toutes", "1", "2", "3", "4", "5 et plus"], key="pieces")
        detail = st.toggle("Voir chaque vente", key="chaque_vente")
    lieu = M.placer(depart) if len(depart) > 2 else None
    if not lieu:
        st.markdown("Lieu introuvable. Essaie avec la rue, la ville ou le code postal.")
        return
    if M.departement(lieu["code"]) in M.SANS_VENTES:
        st.markdown("L'Alsace, la Moselle et Mayotte ne publient pas leurs ventes : pas de prix au m² ici.")
        return
    with st.spinner("Calcul des trajets et lecture des ventes réelles…"):
        autour, trouvees, zone_trajet = M.communes_accessibles(lieu["code"], lieu["lon"], lieu["lat"], E.minutes, E.mode_trajet)
        vendu = M.ventes_de([c["code"] for c in autour])
    st.caption(f"À {E.minutes} min {E.mode_trajet.lower()} de {lieu['adresse']}{', sans les bouchons' if E.mode_trajet == 'En voiture' else ''}."
               + (f" {trouvees} communes trouvées, voici les {len(autour)} plus proches." if trouvees > len(autour) else ""))
    prix = {c["code"]: M.mediane(vendu[c["code"]], E.type_carte, E.pieces) for c in autour}
    carte(autour, prix, pd.concat([M.filtrer(v, E.type_carte, E.pieces) for v in vendu.values()]) if detail else None,
          [b for b in E.biens if b.get("lon") is not None], lieu, zone_trajet)
    dates = pd.concat([v["date"] for v in vendu.values()])
    if len(dates):
        st.caption(f"Ventes signées chez le notaire, de {dates.min():%m/%Y} à {dates.max():%m/%Y}. En orange : tes annonces.")
    lignes = [[escape(c["nom"]), trajet(c), euros(prix[c["code"]][0]), f"{budget['prix'] / prix[c['code']][0]:.0f} m²"]
              for c in sorted((c for c in autour if prix[c["code"]][0]), key=lambda c: prix[c["code"]][0])]
    if lignes:
        tableau(["Commune", "Trajet", "Prix au m²", "Mon budget"], lignes[:4])
        if len(lignes) > 4:
            with st.expander(f"Les {len(lignes) - 4} autres communes"):
                tableau(["Commune", "Trajet", "Prix au m²", "Mon budget"], lignes[4:])
    cible = st.selectbox("Voir les annonces en ligne à", autour, format_func=lambda c: c["nom"], key="commune_annonces")
    zone = M.zone_de(cible["code"])
    for col, (site, lien) in zip(st.columns(2), M.liens_annonces(cible["nom"], (cible.get("codesPostaux") or [""])[0],
                                                                 E.type_carte, budget["prix"])):
        col.link_button(site, lien, icon=":material/open_in_new:", width="stretch")
    st.caption("Ville, type et budget déjà remplis." + (f" Zone {zone} pour le prêt à taux zéro." if zone else ""))


def modifier(bien: dict) -> None:
    i = bien["id"]
    bien["nom"] = st.text_input("Nom", bien["nom"], key=f"nom{i}")
    bien["lien"] = st.text_input("Lien de l'annonce", bien.get("lien", ""), key=f"lien{i}", placeholder="https://…")
    adresse = st.text_input("Adresse ou quartier, avec la ville", bien.get("adresse", ""), key=f"adr{i}")
    if adresse != bien.get("adresse", ""):
        try:
            lieu = M.placer(adresse) if adresse.strip() else None
            bien.update(adresse=adresse, lon=lieu and lieu["lon"], lat=lieu and lieu["lat"],
                        code=lieu and lieu["code"], commune=lieu and lieu["commune"])
            if lieu and M.zone_de(lieu["code"]):
                E[f"zone{i}"] = bien["zone"] = M.zone_de(lieu["code"])
            if adresse.strip() and not lieu:
                st.warning("Adresse introuvable. Essaie avec la rue et la ville.")
        except Exception:
            st.warning("La recherche d'adresse ne répond pas. Réessaie plus tard.")
    if bien.get("lon") is not None:
        st.caption(f"Placé sur la carte à {bien['commune']}.")
    a, b = st.columns(2)
    bien["prix"] = a.number_input("Prix, agence comprise (€)", 1_000, value=bien["prix"], step=1_000, key=f"prix{i}")
    bien["travaux"] = b.number_input("Travaux (€)", 0, value=bien["travaux"], step=1_000, key=f"trav{i}")
    bien["surface"] = a.number_input("Surface (m²)", 5, value=bien["surface"], key=f"surf{i}")
    bien["charges"] = b.number_input("Charges par mois (€)", 0, value=bien["charges"], step=10, key=f"char{i}")
    bien["taxe_fonciere"] = a.number_input("Taxe foncière par an (€)", 0, value=bien["taxe_fonciere"], step=50, key=f"taxe{i}")
    E.setdefault(f"zone{i}", bien["zone"])
    bien["zone"] = b.selectbox("Zone PTZ", R.ZONES, key=f"zone{i}", help="Remplie toute seule quand l'adresse est trouvée.")
    bien["type"] = st.selectbox("Type", R.TYPES, R.TYPES.index(bien["type"]), key=f"type{i}")
    if len(E.biens) > 1 and st.button("Supprimer ce bien", key=f"sup{i}", type="tertiary", icon=":material/delete:"):
        E.biens.remove(bien)
        st.rerun()


def mes_annonces() -> None:
    section("II", "Mes annonces")
    place = st.container()
    choisi = st.selectbox("Voir", [b["id"] for b in E.biens], key="detail",
                          format_func=lambda i: next((b["nom"] or "Sans nom" for b in E.biens if b["id"] == i), ""))
    bien = next(b for b in E.biens if b["id"] == choisi)
    resume = st.container()
    with st.expander("Modifier ce bien"):
        modifier(bien)
    if st.button("Ajouter un bien", icon=":material/add:", type="tertiary"):
        nouveau = max(b["id"] for b in E.biens) + 1
        E.biens.append(dict(BIENS_EXEMPLE[0], nom=f"Bien {nouveau + 1}", id=nouveau, lien=""))
        st.rerun()
    with place:
        lignes = []
        for b in E.biens:
            f = C.financer(b, profil)
            lignes.append([escape(b["nom"]), euros(b["prix"] + b["travaux"]), euros(f["par_mois"]), verdict_effort(f["effort"])])
        tableau(["", "Prix et travaux", "Par mois", "Effort"], lignes)
        st.caption("Par mois : prêt, charges et taxe foncière. Effort : ✕ au-delà des 35 % que les banques acceptent.")
    f = C.financer(bien, profil)
    marge = budget["mensualite"] - f["mensualite"]
    with resume:
        if marge >= 0:
            st.markdown(f"**Dans ma capacité**, avec {euros(marge)} de marge par mois.")
        else:
            trop = -marge / budget["mensualite"] * budget["emprunt"] if budget["mensualite"] else f["emprunt"]
            st.markdown(f"**Au-dessus de ma capacité** : {euros(-marge)} de trop par mois, soit environ {environ(trop)} à négocier ou à apporter.")
        if bien.get("code") and M.departement(bien["code"]) not in M.SANS_VENTES:
            genre = "Maison" if bien["type"].startswith("Maison") else "Appartement"
            try:
                secteur, combien = M.mediane(M.ventes(bien["code"]), genre)
            except Exception:
                secteur = None
            if secteur:
                m2 = bien["prix"] / bien["surface"]
                st.markdown(f"**{abs(m2 / secteur - 1) * 100:.0f}\u00a0% {'au-dessus' if m2 > secteur else 'en dessous'}** du prix médian à "
                            f"{bien['commune']}\u00a0: {euros(m2)} contre {euros(secteur)} par m² ({combien} ventes).")
        ptz = f["ptz"]
        if ptz["montant"]:
            debut = f"rien à rembourser pendant {ptz['differe']} ans" if ptz["differe"] else "remboursé dès le début"
            st.markdown(f"**Prêt à taux zéro possible** : {euros(ptz['montant'])} sur {ptz['duree']} ans, {debut}.")
        if bien.get("lien", "").startswith(("https://", "http://")):
            st.link_button("Ouvrir l'annonce", bien["lien"], icon=":material/open_in_new:")
        with st.expander("Plan de financement"):
            tableau(["", ""], [["Prix", euros(bien["prix"])], ["Travaux", euros(bien["travaux"])],
                               ["Frais de notaire", euros(f["notaire"])], ["Garantie et dossier du prêt", euros(f["frais_pret"])],
                               ["<b>Coût total</b>", f"<b>{euros(f['cout_total'])}</b>"],
                               ["Mon apport", euros(f["cout_total"] - f["emprunt"])], ["Prêt à taux zéro", euros(ptz["montant"])],
                               [f"Prêt principal sur {E.duree} ans", euros(f["principal"])]])
            if not ptz["montant"]:
                st.caption(f"Pas de prêt à taux zéro : {ptz['raison']}.")


# ---------------------------------------------------------------- Décider
def louer_ou_acheter() -> None:
    section("I", "Acheter ou louer")
    choisi = st.selectbox("Bien", [b["id"] for b in E.biens], key="compare",
                          format_func=lambda i: next((b["nom"] or "Sans nom" for b in E.biens if b["id"] == i), ""))
    bien = next(b for b in E.biens if b["id"] == choisi)
    st.slider("Loyer d'un logement équivalent (€ par mois)", min(300, E.loyer), max(2_000, E.loyer), step=10, key="loyer")
    resultat = st.container()
    with st.expander("Hypothèses"):
        a, b = st.columns(2)
        a.number_input("Rendement de mes placements (% par an)", 0.0, 15.0, step=0.5, key="placement",
                       help="Après impôts et frais. C'est l'hypothèse qui change le plus le résultat.")
        b.number_input("Hausse des prix immobiliers (% par an)", -5.0, 10.0, step=0.5, key="hausse_prix")
        a.number_input("Hausse des loyers (% par an)", 0.0, 10.0, step=0.5, key="hausse_loyer")
        b.number_input("Hausse des charges et taxes (% par an)", 0.0, 10.0, step=0.5, key="inflation")
        a.number_input("Entretien (% du prix par an)", 0.0, 5.0, step=0.1, key="entretien")
        b.number_input("Frais à la revente (%)", 0.0, 15.0, step=0.5, key="frais_vente")
        a.number_input("Travaux récupérés à la revente (%)", 0, 150, step=5, key="travaux_recup")
    serie = C.acheter_ou_louer(bien, profil, {k: E[k] for k in ("loyer", "placement", "hausse_prix", "hausse_loyer", "inflation",
                                                               "entretien", "frais_vente", "travaux_recup")})
    # Première année à partir de laquelle acheter reste devant jusqu'au bout
    devant = [s["acheter"] >= s["louer"] for s in serie]
    bascule = next((i for i in range(1, len(serie)) if all(devant[i:])), None)
    with resultat:
        if bascule:
            html(f'<div class="petit">Acheter devient gagnant si je reste au moins</div><div class="moyen">{bascule} an{"s" if bascule > 1 else ""}</div>')
        else:
            html('<div class="petit">Avec ces hypothèses, sur 25 ans</div><div class="moyen">Louer rapporte plus</div>')
        courbes([s["annee"] for s in serie], [("J'achète", [s["acheter"] for s in serie], MARINE),
                                              ("Je loue et je place", [s["louer"] for s in serie], OR)], "Années après l'achat")
        st.caption("Mon patrimoine si je revends cette année-là. Celui qui paie le moins pour se loger place la différence.")
    with st.expander("Les chiffres"):
        tableau(["Si je reste", "J'achète", "Je loue", "Écart"],
                [[f"{n} ans", euros(serie[n]["acheter"]), euros(serie[n]["louer"]),
                  euros(serie[n]["acheter"] - serie[n]["louer"])] for n in (3, 5, 10, 15, 25)])


def mes_etapes() -> None:
    section("II", "Mes étapes")
    total, barre, ouverte = sum(len(v) for v in ETAPES.values()), st.empty(), False
    for phase, points in ETAPES.items():
        faits = sum(p in E.etapes for p in points)
        en_cours = not ouverte and faits < len(points)
        ouverte = ouverte or en_cours
        with st.expander(f"{phase} ({faits} sur {len(points)})", expanded=en_cours):
            for n, point in enumerate(points):
                ok = st.checkbox(point, point in E.etapes, key=f"etape_{phase}_{n}")
                if ok != (point in E.etapes):
                    E.etapes = [p for p in E.etapes if p != point] + [point] * ok
                    st.rerun()
    fait = sum(p in E.etapes for v in ETAPES.values() for p in v)
    barre.progress(fait / total, f"{fait} étape{'s' if fait > 1 else ''} sur {total}")


# ---------------------------------------------------------------- Page
entete = st.container(horizontal=True, vertical_alignment="center", key="entete")
message = st.container()
if E.get("page_chiffres"):
    page_chiffres()
else:
    o_capacite, o_chercher, o_decider = st.tabs(["Capacité", "Chercher", "Décider"], key="onglet", on_change="rerun")
    with o_capacite:
        onglet_capacite()
    if o_chercher.open:
        with o_chercher:
            rappel()
            try:
                le_marche()
            except Exception as e:
                st.error(f"Les données publiques ne répondent pas ({e.__class__.__name__}). Réessaie dans quelques minutes.")
            mes_annonces()
    if o_decider.open:
        with o_decider:
            rappel()
            louer_ou_acheter()
            mes_etapes()

with entete:
    html('<div class="serif marque">Le Chez-moi</div>')
    if S.possible() and not E.erreur and copie(etat()) != E.enregistre:
        if st.button("Enregistrer", type="primary", key="enregistrer"):
            sha, erreur = S.enregistrer(etat(), E.sha)
            if sha:
                E.sha, E.enregistre = sha, copie(etat())
                st.toast("Projet enregistré.")
                st.rerun()
            message.error(erreur)
    if st.button("Terminé" if E.get("page_chiffres") else "Mes chiffres", type="tertiary", key="bouton_chiffres"):
        E.page_chiffres = not E.get("page_chiffres")
        st.rerun()
if E.erreur:
    message.error(E.erreur)

st.divider()
st.caption("Estimations pour préparer le projet, pas une offre de prêt. Barèmes vérifiés le 30 décembre 2026."
           + ("" if S.possible() else f" Chiffres d'exemple, rien n'est enregistré : il manque {S.ce_qui_manque()} (voir le README)."))
