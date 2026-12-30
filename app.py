"""Mon futur chez-moi : préparer l'achat de ma résidence principale, de l'apport jusqu'aux clés."""
import json
from datetime import date
from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import calculs as C
import marche as M
import regles as R
import sauvegarde as S

PAPIER, ENCRE, GRIS, FILET = "#FBF8F1", "#2B2B2B", "#6F6A60", "#E6DFCF"
BLEU, ORANGE, VERT, AMBRE, ROUGE = "#2F6DB0", "#C4672A", "#2E6B45", "#8A5A00", "#A8322A"

# Valeurs d'exemple : à remplacer dans l'application, jamais ici (rien de personnel dans le code)
DEFAUTS = dict(
    achat="Seul", revenus=2_500, primes=0, part_primes="0 %", credits=0, anciennete=3, debut_cdi=date(2026, 9, 1),
    date_achat=date(2029, 9, 1), rfr=25_000, foyer=1, primo=True, moins_35=True,
    livret_val=6_000, livret_mois=100, livret_ok=False, pea_val=8_000, pea_verse=7_000, pea_mois=100, pea_ok=True,
    pea_ouvert=date(2024, 1, 1), cto_val=2_000, cto_verse=2_000, cto_mois=50, cto_ok=True,
    crypto_val=0, crypto_verse=0, crypto_mois=0, crypto_ok=False, salariale_val=3_000, salariale_verse=2_500,
    salariale_mois=0, salariale_ok=True, r_sur=1.5, r_bourse=6.0, chute=30, choix="Prudent", mode_apport="Les frais",
    revenus2=2_200, credits2=0, rfr2=22_000, apport2=10_000, duree=25, taux=R.TAUX_MOYENS[25], assurance=0.15,
    ville="La Rochelle", rayon=10, type_carte="Appartement", pieces="Toutes", loyer=750, placement=5.0, hausse_prix=1.5,
    hausse_loyer=1.5, inflation=2.0, entretien=0.7, frais_vente=5.0, travaux_recup=70, etapes=[])
# (clé, nom, impôt sur les gains, aide). L'impôt du PEA dépend de son âge le jour de l'achat.
COMPTES = [("livret", "Livrets", 0, "Livret A, LDDS, LEP, PEL…"),
           ("pea", "PEA", None, "Avant 5 ans, un retrait ferme le plan."),
           ("cto", "Compte-titres", R.IMPOT_PLEIN, "Actions, ETF, or, espèces du compte."),
           ("crypto", "Crypto", R.IMPOT_PLEIN, ""),
           ("salariale", "Épargne salariale", R.IMPOT_PEA,
            "PEE, PER collectif : déblocable pour acheter sa résidence principale, à confirmer avec le gestionnaire. "
            "Versé : tes versements et ceux de l'employeur.")]
MODES_APPORT = ["Aucun", "Les frais", "Le maximum"]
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

st.set_page_config(page_title="Mon futur chez-moi", page_icon="🔑", layout="centered")
st.markdown(f"""<style>
.stApp {{background: {PAPIER}; color: {ENCRE};}}
[data-testid="stHeader"] {{background: transparent;}}
.block-container {{padding-top: 3.5rem; max-width: 760px;}}
.bandeau {{display: flex; justify-content: space-between; gap: 8px; padding: 12px 14px; margin-bottom: 6px; background: #1F3A5F; border-radius: 8px;}}
.bandeau span {{display: block; font-size: 12.5px; color: #C9D5E6;}}
.bandeau b {{font-size: 18px; font-weight: 600; color: #FFFFFF; white-space: nowrap; font-variant-numeric: tabular-nums;}}
.point {{display: flex; gap: 12px; padding: 9px 0; border-bottom: 1px solid {FILET}; font-size: 14.5px;}}
.point > span {{font-size: 17px; width: 16px; text-align: center;}}
.gros {{font-family: Newsreader, Georgia, serif; font-size: 40px; line-height: 1.1; font-weight: 500;}}
.petit {{color: {GRIS}; font-size: 14px;}}
.stApp table.t {{width: 100%; border-collapse: collapse; font-size: 14px; font-variant-numeric: tabular-nums; margin: 4px 0 14px;}}
.stApp .t th, .stApp .t td {{padding: 9px 0 9px 8px; border: none; border-bottom: 1px solid {FILET}; text-align: right; font-weight: 400;}}
.stApp .t th:first-child, .stApp .t td:first-child {{text-align: left; padding-left: 0;}}
.stApp .t thead th {{color: {GRIS}; font-size: 12.5px; border-bottom: 1px solid {ENCRE}; vertical-align: bottom;}}
.stApp h1 {{font-size: 32px;}}
.stApp h3 {{font-size: 21px;}}
</style>""", unsafe_allow_html=True)


def euros(x: float) -> str:
    return f"{x:,.0f}".replace(",", "\u202f").replace("-", "−") + "\u00a0€"


def environ(x: float) -> str:
    """Arrondi au millier : une capacité d'emprunt n'est pas connue à l'euro près."""
    return euros(round(x, -3))


def pct(x: float) -> str:
    return f"{x * 100:.0f}\u00a0%"


def tableau(entetes: list, lignes: list) -> None:
    st.markdown('<table class="t"><thead><tr>' + "".join(f"<th>{e}</th>" for e in entetes) + "</tr></thead><tbody>"
                + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>" for l in lignes)
                + "</tbody></table>", unsafe_allow_html=True)


def chiffre(legende: str, valeur: str, suite: str = "") -> None:
    st.markdown(f'<div class="petit">{legende}</div><div class="gros">{valeur}</div><div class="petit" style="margin-bottom:12px">{suite}</div>',
                unsafe_allow_html=True)


def verdict_effort(effort: float) -> str:
    if effort <= 0.33:
        return f'<span style="color:{VERT}">✓ {pct(effort)}</span>'
    if effort <= R.EFFORT_MAX:
        return f'<span style="color:{AMBRE}">≈ {pct(effort)}</span>'
    return f'<span style="color:{ROUGE}">✕ {pct(effort)}</span>'


def courbes(x: list, series: list, titre_x: str) -> None:
    """series : [(nom, valeurs, couleur)], nommées au bout de chaque ligne et dans la légende."""
    fig = go.Figure()
    for nom, y, couleur in series:
        fig.add_scatter(x=x, y=y, name=nom, mode="lines", line=dict(color=couleur, width=2.5),
                        customdata=[euros(v) for v in y], hovertemplate="%{customdata}")
    fig.update_layout(height=320, margin=dict(l=0, r=8, t=8, b=0), paper_bgcolor=PAPIER, plot_bgcolor=PAPIER,
                      hovermode="x unified", font=dict(family="Inter, sans-serif", color=ENCRE, size=13),
                      separators=", ", legend=dict(orientation="h", y=1.14, x=0), dragmode=False)
    fig.update_xaxes(title=titre_x, showgrid=False, fixedrange=True)
    fig.update_yaxes(gridcolor=FILET, zerolinecolor=GRIS, tickformat=",.0f", ticksuffix=" €", fixedrange=True)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def etat() -> dict:
    """Tout ce qui est enregistré : les réponses et les biens."""
    def simple(v):
        return v.isoformat() if isinstance(v, date) else v
    return {"reponses": {k: simple(st.session_state[k]) for k in DEFAUTS}, "biens": st.session_state.biens}


def copie(x):
    return json.loads(json.dumps(x))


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


st.title("Mon futur chez-moi")
barre_haut = st.container()
bandeau = st.container()
o_capacite, o_moi, o_carte, o_biens, o_louer, o_etapes = st.tabs(
    ["Capacité", "Moi", "Carte", "Biens", "Louer ?", "Étapes"], key="onglet", on_change="rerun")

# ---------------------------------------------------------------- Moi
with o_moi:
    st.caption("Tous les chiffres affichés au départ sont des exemples. Remplace-les par les tiens.")
    a_deux = st.segmented_control("J'achète", ["Seul", "À deux"], key="achat", required=True, on_change=changer_achat) == "À deux"
    a, b = st.columns(2)
    achat_le = a.date_input("Date d'achat prévue", min_value=date.today(), format="DD/MM/YYYY", key="date_achat")
    mois = max(0, (achat_le.year - date.today().year) * 12 + achat_le.month - date.today().month)
    foyer = b.number_input("Personnes dans le logement", 1, 8, key="foyer")

    st.subheader("Mes revenus à ce moment-là")
    a, b = st.columns(2)
    salaire = a.number_input("Salaire net par mois, 13e mois lissé (€)", 0, step=50, key="revenus", help="Avant impôt.")
    primes = b.number_input("Primes nettes par an (€)", 0, step=100, key="primes", help="Hors 13e mois et intéressement.")
    part_primes = a.segmented_control("Part des primes que la banque retient", ["0 %", "50 %", "100 %"], key="part_primes",
                                      required=True, help="Au cas par cas, selon leur régularité. 0 % est le plus prudent.")
    credits = b.number_input("Mes crédits en cours, par mois (€)", 0, step=20, key="credits")
    debut_cdi = a.date_input("Début ou reprise de mon CDI", format="DD/MM/YYYY", key="debut_cdi")
    anciennete = b.number_input("Ancienneté reconnue à cette date (années)", 0, 40, key="anciennete")
    rfr = a.number_input("Mon revenu fiscal de référence (€)", 0, step=500, key="rfr",
                         help=f"Celui de {achat_le.year - 2} pour un achat en {achat_le.year}. Il sert pour le PTZ.")
    revenus = salaire + primes / 12 * int(part_primes.split()[0]) / 100

    st.subheader("Mon épargne")
    st.caption("Coche ce que tu accepterais d'utiliser pour acheter. Le reste est ta réserve.")
    pea_5_ans = (achat_le.year - 5, achat_le.month, achat_le.day) >= (
        st.session_state.pea_ouvert.year, st.session_state.pea_ouvert.month, st.session_state.pea_ouvert.day)
    comptes = []
    for cle, nom, impot, aide in COMPTES:
        val, ok = st.session_state[f"{cle}_val"], st.session_state[f"{cle}_ok"]
        with st.expander(f"{nom} : {euros(val)}{', utilisé' if ok and val else ', gardé' if val else ''}"):
            a, b = st.columns(2)
            val = a.number_input("Valeur aujourd'hui (€)", 0, step=100, key=f"{cle}_val", help=aide or None)
            verse = b.number_input("Dont versé (€)", 0, step=100, key=f"{cle}_verse",
                                   help="Sert à calculer les gains, donc l'impôt.") if cle != "livret" else 0
            par_mois = (b if cle == "livret" else a).number_input("Ajouté chaque mois (€)", 0, step=10, key=f"{cle}_mois")
            if cle == "pea":
                b.date_input("Ouvert le", min_value=date(1992, 1, 1), format="DD/MM/YYYY", key="pea_ouvert")
                impot = R.IMPOT_PEA if pea_5_ans else R.IMPOT_PLEIN
            ok = st.checkbox("Utilisable pour acheter", key=f"{cle}_ok")
        comptes.append(dict(cle=cle, nom=nom, val=val, verse=verse, mois=par_mois, impot=impot, ok=ok))
    with st.expander("Rendements supposés"):
        a, b = st.columns(2)
        r_sur = a.number_input("Livrets (% par an)", 0.0, 10.0, step=0.1, key="r_sur")
        r_bourse = b.number_input("PEA et compte-titres (% par an)", 0.0, 15.0, step=0.5, key="r_bourse")
        chute = st.slider("Chute de la bourse juste avant l'achat (%)", 0, 50, step=5, key="chute",
                          help="La crypto perd le double. Crypto et épargne salariale sont supposées stables avant la chute.")
    for c in comptes:
        rendement = {"livret": r_sur, "pea": r_bourse, "cto": r_bourse}.get(c["cle"], 0)
        baisse = {"livret": 0, "crypto": 2}.get(c["cle"], 1) * chute / 100
        fin, verse = C.projeter(c["val"], c["mois"], rendement, mois), c["verse"] + c["mois"] * mois
        c["normal"] = C.net_impot(fin, verse, c["impot"])
        c["prudent"] = C.net_impot(fin * (1 - baisse), verse, c["impot"])
    tableau([f"Net d'impôt au {achat_le:%m/%Y}", "Si tout va bien", f"Bourse à −{chute} %"],
            [[c["nom"] + ("" if c["ok"] else " (gardé)"), euros(c["normal"]), euros(c["prudent"])] for c in comptes if c["normal"]]
            + [["<b>Utilisable pour acheter</b>"] + [f"<b>{euros(sum(c[k] for c in comptes if c['ok']))}</b>"
                                                    for k in ("normal", "prudent")]])
    choix = st.segmented_control("Estimation à retenir", ["Prudent", "Si tout va bien"], key="choix", required=True)
    cas = "prudent" if choix == "Prudent" else "normal"
    epargne, dispo = sum(c[cas] for c in comptes), sum(c[cas] for c in comptes if c["ok"])

    if a_deux:
        st.subheader("L'autre personne")
        a, b = st.columns(2)
        revenus2 = a.number_input("Ses revenus nets par mois, avant impôt (€)", 0, step=50, key="revenus2")
        credits2 = b.number_input("Ses autres crédits par mois (€)", 0, step=20, key="credits2")
        rfr2 = a.number_input("Son revenu fiscal de référence (€)", 0, step=500, key="rfr2")
        apport2 = b.number_input("Son apport le jour de l'achat (€)", 0, step=500, key="apport2")
    primo = st.checkbox("Aucun acheteur n'a été propriétaire de son logement ces 2 dernières années", key="primo")
    moins_35 = st.checkbox("Tous les acheteurs auront moins de 35 ans", key="moins_35")

    st.subheader("Le prêt")
    a, b, c = st.columns(3)
    duree = a.selectbox("Durée (années)", [15, 20, 25], key="duree", on_change=changer_duree)
    taux = b.number_input("Taux (%)", 0.0, 12.0, step=0.05, key="taux", help="Moyenne de décembre 2026, hors assurance.")
    assurance = c.number_input("Assurance (%)", 0.0, 1.0, step=0.01, key="assurance", help="Par an, sur le montant emprunté.")

# ---------------------------------------------------------------- Capacité : le fil rouge
def avec_apport(p: dict, mode: str, disponible: float) -> dict:
    """Le profil avec l'apport correspondant au choix."""
    frais = C.frais_achat(C.prix_max(dict(p, apport=0))["emprunt"])
    return dict(p, apport={"Aucun": 0.0, "Les frais": min(frais, disponible)}.get(mode, disponible))


profil_seul = dict(revenus=revenus, credits=credits, rfr=rfr, foyer=foyer, primo=primo, moins_35=moins_35,
                   taux=taux, duree=duree, assurance=assurance)
profil = profil_seul
dispo_seul = dispo
if a_deux:
    epargne, dispo = epargne + apport2, dispo + apport2
    revenus, credits = revenus + revenus2, credits + credits2
    profil = dict(profil_seul, revenus=revenus, credits=credits, rfr=rfr + rfr2)
profil = avec_apport(profil, st.session_state.mode_apport, dispo)
budget = C.prix_max(profil)
reste = revenus - credits - budget["mensualite"]

with bandeau:
    st.markdown('<div class="bandeau">' + "".join(
        f'<div><span>{nom}</span><b>{valeur}</b></div>' for nom, valeur in
        [("Prêt possible", environ(budget["emprunt"])), ("Bien jusqu'à", environ(budget["prix"])),
         ("Par mois", euros(budget["mensualite"]))]) + "</div>", unsafe_allow_html=True)

with o_capacite:
    chiffre("La banque peut nous prêter environ" if a_deux else "La banque peut me prêter environ", environ(budget["emprunt"]),
            f"sur {duree} ans à {taux:.2f} %, soit {euros(budget['mensualite'])} par mois assurance comprise".replace(".", ","))
    if a_deux:
        seul = C.prix_max(avec_apport(profil_seul, st.session_state.mode_apport, dispo_seul))
        st.markdown(f"Seul, ce serait **{environ(seul['emprunt'])}** de prêt.")
    st.markdown(f"Il reste **{euros(reste)}** par mois pour vivre, avant l'impôt, la taxe foncière et les charges.")

    st.subheader("Avec ou sans apport")
    mode = st.segmented_control("Apport", MODES_APPORT, key="mode_apport", required=True, label_visibility="collapsed")
    lignes = []
    for nom in MODES_APPORT:
        p = avec_apport(profil, nom, dispo)
        gras = ("<b>", "</b>") if nom == mode else ("", "")
        lignes.append([gras[0] + str(x) + gras[1] for x in (nom, euros(p["apport"]), environ(C.prix_max(p)["prix"]),
                                                            euros(epargne - p["apport"]))])
    tableau(["Choix", "Apport", "Bien jusqu'à", "Épargne gardée"], lignes)
    st.caption("Pour un bien ancien sans travaux, frais de notaire et de prêt compris. Ton choix sert dans toute l'application.")

    st.subheader("Ce que la banque verra")
    paies = (achat_le.year - debut_cdi.year) * 12 + achat_le.month - debut_cdi.month
    frais = C.frais_achat(budget["emprunt"])
    garde = epargne - profil["apport"]
    ans = f"{anciennete} an{'s' if anciennete > 1 else ''}"
    adultes = 2 if a_deux else 1
    points = [
        ("ok" if paies >= 3 and anciennete >= 1 else "moyen" if paies >= 3 else "non", "CDI",
         f"{paies} fiches de paie avant l'achat, {ans} d'ancienneté au départ" if paies >= 3
         else "Moins de 3 fiches de paie au nouveau salaire : décale l'achat"),
        ("ok" if not credits else "moyen", "Crédits en cours",
         "Aucun" if not credits else f"{euros(credits)} par mois, soit {euros(C.prix_max(dict(profil, credits=0))['emprunt'] - budget['emprunt'])} de prêt en moins"),
        ("ok" if reste >= 1_000 * adultes else "moyen" if reste >= 800 * adultes else "non", "Reste pour vivre",
         f"{euros(reste)}, les banques demandent souvent 800 à 1 000 € par adulte"),
        ("ok" if profil["apport"] >= frais * 0.98 else "moyen", "Apport",
         "Il couvre les frais" if profil["apport"] >= frais * 0.98 else "Prêt sans apport : accordé au cas par cas" if not profil["apport"]
         else f"Il manque {euros(frais - profil['apport'])} pour couvrir les frais"),
        ("ok" if garde >= 6 * budget["mensualite"] else "moyen" if garde >= 3 * budget["mensualite"] else "non", "Épargne après l'achat",
         f"{euros(garde)}, soit {garde / budget['mensualite'] if budget['mensualite'] else 0:.0f} mensualités"),
    ]
    signes = {"ok": (VERT, "✓"), "moyen": (AMBRE, "≈"), "non": (ROUGE, "✕")}
    st.markdown("".join(f'<div class="point"><span style="color:{signes[e][0]}">{signes[e][1]}</span><div><b>{nom}</b><br>{texte}</div></div>'
                        for e, nom, texte in points), unsafe_allow_html=True)
    if any(c["cle"] == "pea" and c["ok"] and c["val"] for c in comptes) and not pea_5_ans:
        st.warning("Ton PEA aura moins de 5 ans le jour de l'achat : un retrait le fermerait, avec 31,4 % d'impôt sur les gains.")

    if primes:
        st.subheader("Si la banque compte mes primes")
        base = revenus - primes / 12 * int(part_primes.split()[0]) / 100
        cas_primes = [(part, C.prix_max(dict(profil, revenus=base + primes / 12 * part / 100))) for part in (0, 50, 100)]
        tableau(["Part retenue", "Prêt", "Bien jusqu'à"], [[f"{part} %", environ(x["emprunt"]), environ(x["prix"])] for part, x in cas_primes])

    st.subheader("Si le taux ou la durée change")
    tableau(["Taux"] + [f"{d} ans" for d in (15, 20, 25)],
            [[f"{t:.2f} %".replace(".", ",")] + [environ(C.prix_max(profil, max(t, 0), d)["prix"]) for d in (15, 20, 25)]
             for t in (taux - 0.5, taux, taux + 0.5, taux + 1)])
    st.caption("Prix maximal du bien. Règle des banques : 35 % des revenus au plus, assurance comprise, sur 25 ans au plus.")

    st.subheader("Mettre plus d'apport ou rester investi")
    st.markdown(f"Rester investi devient gagnant à partir de **{C.rendement_equilibre(profil):.1f}\u00a0% par an**.".replace(".", ",", 1))
    tableau(["Rendement de la bourse", f"Gain ou perte en {duree} ans"],
            [[f"{x} %", euros(C.rester_investi(10_000, profil, x))] for x in (3, 4, 5, 6, 7)])
    st.caption("Pour 10 000 € laissés dans un PEA plutôt que mis en apport, après prélèvements sociaux.")

# ---------------------------------------------------------------- Carte
def carte(autour: list, prix: dict, vendues, epingles: list) -> None:
    """Communes colorées selon le prix médian au m², ventes une par une si `vendues`, annonces en orange."""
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
                                    f"Mon budget : {budget['prix'] / prix[c['code']][0]:.0f} m²" for c in c_ok],
                              hovertemplate="%{text}<extra></extra>")
    else:
        bas, haut = vendues["prix_m2"].quantile([0.05, 0.95]) if len(vendues) else (0, 1)
        fig.add_scattermap(lon=vendues["lon"], lat=vendues["lat"], mode="markers",
                           marker=dict(size=9, color=vendues["prix_m2"], colorscale=BLEUS, cmin=bas, cmax=haut, opacity=0.85,
                                       colorbar=barre_prix, showscale=True),
                           text=[f"<b>{escape(v.adresse)}</b><br>{euros(v.prix_m2)} / m²<br>{euros(v.prix)}, {v.surface:.0f} m²<br>"
                                 f"vendu en {v.date:%m/%Y}" for v in vendues.itertuples()],
                           hovertemplate="%{text}<extra></extra>")
    if epingles:
        lon, lat = [b["lon"] for b in epingles], [b["lat"] for b in epingles]
        fig.add_scattermap(lon=lon, lat=lat, mode="markers", marker=dict(size=21, color="#FFFFFF"), hoverinfo="skip")
        fig.add_scattermap(lon=lon, lat=lat, mode="markers", marker=dict(size=15, color=ORANGE),
                           text=[f"<b>{escape(b['nom'])}</b><br>{euros(b['prix'])}, {b['surface']} m²<br>"
                                 f"{euros(b['prix'] / b['surface'])} / m²" for b in epingles],
                           hovertemplate="%{text}<extra></extra>")
    x, y = autour[0]["centre"]["coordinates"]
    zoom = 12 if vendues is not None else 9.9 - max(0, (max(c["km"] for c in autour) - 8) / 12)
    fig.update_layout(height=430, margin=dict(l=0, r=0, t=0, b=44), paper_bgcolor=PAPIER, showlegend=False, separators=", ",
                      font=dict(family="Inter, sans-serif", color=ENCRE, size=12),
                      map=dict(style=FOND_CARTE, center=dict(lon=x, lat=y), zoom=zoom))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "scrollZoom": True})


FOND_CARTE = "carto-positron"
with o_carte:
    if o_carte.open:
        a, b = st.columns(2)
        ville = a.text_input("Ville", key="ville")
        rayon = b.slider("Autour (km)", 0, 30, step=5, key="rayon")
        type_carte = a.segmented_control("Type", ["Appartement", "Maison"], key="type_carte", required=True)
        pieces = b.selectbox("Pièces", ["Toutes", "1", "2", "3", "4", "5 et plus"], key="pieces")
        try:
            villes = M.chercher_ville(ville.strip()) if ville.strip() else []
            if len(villes) > 1:
                ici = st.selectbox("Commune", villes, key="commune",
                                   format_func=lambda v: f"{v['nom']} ({v['codesPostaux'][0] if v.get('codesPostaux') else v['code']})")
            else:
                ici = villes[0] if villes else None
            if not ici:
                st.info("Ville introuvable. Vérifie l'orthographe.")
            elif M.departement(ici["code"]) in M.SANS_VENTES:
                st.info("L'Alsace, la Moselle et Mayotte ne publient pas leurs ventes : pas de prix au m² ici.")
            else:
                with st.spinner("Lecture des ventes réelles…"):
                    lon, lat = ici["centre"]["coordinates"]
                    autour = M.communes_autour(ici["code"], lon, lat, max(rayon, 1))
                    vendu = M.ventes_de([c["code"] for c in autour])
                prix = {c["code"]: M.mediane(vendu[c["code"]], type_carte, pieces) for c in autour}
                detail = st.toggle("Voir chaque vente", key="chaque_vente")
                epingles = [b for b in st.session_state.biens if b.get("lon") is not None]
                carte(autour, prix, pd.concat([M.filtrer(v, type_carte, pieces) for v in vendu.values()]) if detail else None, epingles)
                dates = pd.concat([v["date"] for v in vendu.values()])
                if len(dates):
                    st.caption(f"Prix médian des ventes signées chez le notaire, de {dates.min():%m/%Y} à {dates.max():%m/%Y}. "
                               "Points orange : tes annonces.")
                classe = sorted((c for c in autour if prix[c["code"]][0]), key=lambda c: prix[c["code"]][0])
                tableau(["Commune", "Prix au m²", "Mon budget", "Zone PTZ"],
                        [[escape(c["nom"]), euros(prix[c["code"]][0]), f"{budget['prix'] / prix[c['code']][0]:.0f} m²",
                          M.zone_de(c["code"]) or "?"] for c in classe])
                st.caption(f"Mon budget : surface possible avec {euros(budget['prix'])}. "
                           f"Les communes avec moins de {M.VENTES_MIN} ventes ne sont pas affichées.")

                st.subheader("Annonces en ligne")
                cible = st.selectbox("Commune", autour, format_func=lambda c: c["nom"], key="commune_annonces")
                code_postal = (cible.get("codesPostaux") or [""])[0]
                for col, (site, lien) in zip(st.columns(2), M.liens_annonces(cible["nom"], code_postal, type_carte, budget["prix"])):
                    col.link_button(f"Voir sur {site}", lien, icon=":material/open_in_new:", width="stretch")
                st.caption(f"Recherche déjà remplie : {type_carte.lower()}, {euros(budget['prix'] // 1000 * 1000)} maximum. "
                           "Une annonce te plaît ? Ajoute-la dans l'onglet Biens, elle apparaîtra sur la carte.")
        except Exception as e:
            st.error(f"Les données publiques ne répondent pas ({e.__class__.__name__}). Réessaie dans quelques minutes.")

# ---------------------------------------------------------------- Biens
with o_biens:
    place = st.container()
    st.subheader("Modifier les biens")
    for bien in list(st.session_state.biens):
        i = bien["id"]
        with st.expander(bien["nom"] or "Sans nom"):
            bien["nom"] = st.text_input("Nom", bien["nom"], key=f"nom{i}")
            bien["lien"] = st.text_input("Lien de l'annonce", bien.get("lien", ""), key=f"lien{i}", placeholder="https://…")
            adresse = st.text_input("Adresse ou quartier, avec la ville", bien.get("adresse", ""), key=f"adr{i}")
            if adresse != bien.get("adresse", ""):
                try:
                    lieu = M.placer(adresse) if adresse.strip() else None
                    bien.update(adresse=adresse, lon=lieu and lieu["lon"], lat=lieu and lieu["lat"],
                                code=lieu and lieu["code"], commune=lieu and lieu["commune"])
                    if lieu and M.zone_de(lieu["code"]):
                        st.session_state[f"zone{i}"] = bien["zone"] = M.zone_de(lieu["code"])
                    if adresse.strip() and not lieu:
                        st.warning("Adresse introuvable. Essaie avec la rue et la ville.")
                except Exception:
                    st.warning("La recherche d'adresse ne répond pas. Réessaie plus tard.")
            if bien.get("lon") is not None:
                st.caption(f"Placé sur la carte à {bien['commune']}, zone PTZ {bien['zone']}.")
            a, b = st.columns(2)
            bien["prix"] = a.number_input("Prix, agence comprise (€)", 1_000, value=bien["prix"], step=1_000, key=f"prix{i}")
            bien["travaux"] = b.number_input("Travaux (€)", 0, value=bien["travaux"], step=1_000, key=f"trav{i}")
            bien["type"] = a.selectbox("Type", R.TYPES, R.TYPES.index(bien["type"]), key=f"type{i}")
            bien["zone"] = b.selectbox("Zone PTZ", R.ZONES, R.ZONES.index(bien["zone"]), key=f"zone{i}",
                                       help="Remplie toute seule quand l'adresse est trouvée.")
            bien["surface"] = a.number_input("Surface (m²)", 5, value=bien["surface"], key=f"surf{i}")
            bien["charges"] = b.number_input("Charges par mois (€)", 0, value=bien["charges"], step=10, key=f"char{i}")
            bien["taxe_fonciere"] = a.number_input("Taxe foncière par an (€)", 0, value=bien["taxe_fonciere"], step=50, key=f"taxe{i}")
            if len(st.session_state.biens) > 1 and st.button("Supprimer ce bien", key=f"sup{i}"):
                st.session_state.biens.remove(bien)
                st.rerun()
    if st.button("Ajouter un bien", icon=":material/add:"):
        nouveau = max(b["id"] for b in st.session_state.biens) + 1
        st.session_state.biens.append(dict(BIENS_EXEMPLE[0], nom=f"Bien {nouveau + 1}", id=nouveau))
        st.rerun()

    biens = st.session_state.biens
    plans = {b["id"]: C.financer(b, profil) for b in biens}
    with place:
        tableau(["Bien", "Prix au m²", "Par mois, tout compris", "Effort"],
                [[escape(b["nom"]), euros((b["prix"] + b["travaux"]) / b["surface"]), euros(plans[b["id"]]["par_mois"]),
                  verdict_effort(plans[b["id"]]["effort"])] for b in biens])
        st.caption("Par mois : prêt, assurance, charges et taxe foncière la première année. Prix au m² travaux compris. "
                   "Effort : ✓ jusqu'à 33 %, ≈ jusqu'à 35 %, ✕ au-delà de la règle des banques.")
        vu = st.selectbox("Voir le détail de", biens, format_func=lambda b: b["nom"], key="detail")
        f = plans[vu["id"]]
        lignes = [["Prix", euros(vu["prix"])], ["Travaux", euros(vu["travaux"])],
                  ["Frais de notaire", euros(f["notaire"])], ["Garantie et dossier du prêt", euros(f["frais_pret"])],
                  ["<b>Coût total</b>", f"<b>{euros(f['cout_total'])}</b>"],
                  ["Mon apport", euros(f["cout_total"] - f["emprunt"])],
                  ["Prêt à taux zéro", euros(f["ptz"]["montant"])],
                  [f"Prêt principal sur {duree} ans", euros(f["principal"])]]
        tableau(["Plan de financement", ""], lignes)
        if vu.get("code") and M.departement(vu["code"]) not in M.SANS_VENTES:
            try:
                genre = "Maison" if vu["type"].startswith("Maison") else "Appartement"
                secteur, combien = M.mediane(M.ventes(vu["code"]), genre)
            except Exception:
                secteur = None
            if secteur:
                ecart = vu["prix"] / vu["surface"] / secteur - 1
                st.markdown(f"**{abs(ecart) * 100:.0f}\u00a0% {'au-dessus' if ecart > 0 else 'en dessous'}** du prix médian à "
                            f"{vu['commune']}\u00a0: {euros(vu['prix'] / vu['surface'])} contre {euros(secteur)} par m² "
                            f"({combien} ventes, {genre.lower()}s).")
        if vu.get("lien", "").startswith(("https://", "http://")):
            st.link_button("Ouvrir l'annonce", vu["lien"], icon=":material/open_in_new:")
        marge = budget["mensualite"] - f["mensualite"]
        if marge >= 0:
            st.markdown(f"**Dans ma capacité** : il reste {euros(marge)} de marge sur la mensualité.")
        else:
            st.markdown(f"**Au-dessus de ma capacité** : la mensualité dépasse de {euros(-marge)}. "
                        f"Il faudrait environ {euros(-marge / budget['mensualite'] * budget['emprunt'])} de moins à emprunter."
                        if budget["mensualite"] else "**Au-dessus de ma capacité.**")
        p = f["ptz"]
        if p["montant"]:
            debut = f"sans rien rembourser pendant {p['differe']} ans" if p["differe"] else "remboursé dès le début"
            st.success(f"PTZ possible, {p['raison']} : {p['duree']} ans, {debut}. Mensualité lissée avec le prêt principal.",
                       icon=":material/check_circle:")
        else:
            st.info(f"Pas de PTZ : {p['raison']}.", icon=":material/info:")

# ---------------------------------------------------------------- Acheter ou louer
with o_louer:
    bien = st.selectbox("Bien", biens, format_func=lambda b: b["nom"], key="compare")
    a, b = st.columns(2)
    loyer = a.number_input("Loyer d'un logement équivalent, charges comprises (€)", 0, step=10, key="loyer")
    placement = b.number_input("Rendement de mes placements (% par an)", 0.0, 15.0, step=0.5, key="placement",
                               help="Après impôts et frais. C'est l'hypothèse qui change le plus le résultat.")
    with st.expander("Autres hypothèses"):
        a, b = st.columns(2)
        h = dict(loyer=loyer, placement=placement,
                 hausse_prix=a.number_input("Hausse des prix immobiliers (% par an)", -5.0, 10.0, step=0.5, key="hausse_prix"),
                 hausse_loyer=b.number_input("Hausse des loyers (% par an)", 0.0, 10.0, step=0.5, key="hausse_loyer"),
                 inflation=a.number_input("Hausse des charges et taxes (% par an)", 0.0, 10.0, step=0.5, key="inflation"),
                 entretien=b.number_input("Entretien (% du prix par an)", 0.0, 5.0, step=0.1, key="entretien"),
                 frais_vente=a.number_input("Frais à la revente (%)", 0.0, 15.0, step=0.5, key="frais_vente"),
                 travaux_recup=b.number_input("Travaux récupérés à la revente (%)", 0, 150, step=5, key="travaux_recup"))
    serie = C.acheter_ou_louer(bien, profil, h)
    # Première année à partir de laquelle acheter reste devant jusqu'au bout
    devant = [s["acheter"] >= s["louer"] for s in serie]
    bascule = next((i for i in range(1, len(serie)) if all(devant[i:])), None)
    if bascule:
        chiffre("Acheter devient gagnant si je reste au moins", f"{bascule} an{'s' if bascule > 1 else ''}")
    else:
        chiffre("Avec ces hypothèses, sur 25 ans", "Louer rapporte plus" if not devant[-1] else "Résultat serré")
    courbes([s["annee"] for s in serie], [("J'achète", [s["acheter"] for s in serie], BLEU),
                                          ("Je loue et je place", [s["louer"] for s in serie], ORANGE)],
            "Années après l'achat")
    st.caption("Mon patrimoine dans chaque cas, si je revends cette année-là. À égalité de dépense : celui qui paie le moins "
               "pour se loger place la différence chaque mois.")
    tableau(["Si je reste", "J'achète", "Je loue", "Écart"],
            [[f"{n} ans", euros(serie[n]["acheter"]), euros(serie[n]["louer"]),
              euros(serie[n]["acheter"] - serie[n]["louer"])] for n in (3, 5, 10, 15, 25)])

# ---------------------------------------------------------------- Étapes
with o_etapes:
    fait = 0
    total = sum(len(v) for v in ETAPES.values())
    barre = st.empty()
    for phase, points in ETAPES.items():
        st.subheader(phase)
        for n, point in enumerate(points):
            ok = st.checkbox(point, point in st.session_state.etapes, key=f"etape_{phase}_{n}")
            fait += ok
            if ok != (point in st.session_state.etapes):
                st.session_state.etapes = [p for p in st.session_state.etapes if p != point] + [point] * ok
    barre.progress(fait / total, f"{fait} étape{'s' if fait > 1 else ''} sur {total}")

# ---------------------------------------------------------------- Enregistrement
with barre_haut:
    if st.session_state.erreur:
        st.error(st.session_state.erreur)
    elif not S.possible():
        st.caption("Rien n'est enregistré pour l'instant : il manque le jeton GitHub (voir le README).")
    elif copie(etat()) != st.session_state.enregistre:
        if st.button("Enregistrer mes changements", type="primary", icon=":material/save:"):
            sha, erreur = S.enregistrer(etat(), st.session_state.sha)
            if sha:
                st.session_state.sha, st.session_state.enregistre = sha, copie(etat())
                st.toast("Projet enregistré.")
                st.rerun()
            st.error(erreur)
    else:
        st.caption("Tout est enregistré." if st.session_state.sha else "Tes changements pourront être enregistrés ici.")

st.divider()
st.caption("Estimations pour préparer le projet, pas une offre de prêt. Barèmes vérifiés le 30 décembre 2026 (`regles.py`).")
