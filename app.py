"""Mon futur chez-moi : préparer l'achat de ma résidence principale, de l'apport jusqu'aux clés."""
from html import escape

import plotly.graph_objects as go
import streamlit as st

import calculs as C
import regles as R

PAPIER, ENCRE, GRIS, FILET = "#FBF8F1", "#2B2B2B", "#6F6A60", "#E6DFCF"
BLEU, ORANGE, VERT, AMBRE, ROUGE = "#2F6DB0", "#C4672A", "#2E6B45", "#8A5A00", "#A8322A"

# Valeurs d'exemple : à remplacer dans l'application, jamais ici (rien de personnel dans le code)
BIENS_EXEMPLE = [
    dict(nom="T2 ancien", zone="B1", type="Ancien", prix=160_000, travaux=0, surface=42, taxe_fonciere=1_000, charges=90),
    dict(nom="T3 à rénover", zone="B2", type="Ancien", prix=105_000, travaux=40_000, surface=62, taxe_fonciere=1_100, charges=80),
    dict(nom="T2 neuf", zone="B1", type="Appartement neuf", prix=205_000, travaux=0, surface=43, taxe_fonciere=900, charges=80),
]
ETAPES = {
    "Dès maintenant": ["Fixer mon critère n° 1 : la ville, la surface ou le prix",
                       "Mettre l'apport nécessaire à l'abri au fil du temps",
                       "Garder une épargne de précaution, à part de l'apport"],
    "1 an avant": ["Avoir un revenu stable : les banques préfèrent un CDI, période d'essai terminée",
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


if "biens" not in st.session_state:
    st.session_state.biens = [dict(b, id=i) for i, b in enumerate(BIENS_EXEMPLE)]

st.title("Mon futur chez-moi")
o_moi, o_budget, o_biens, o_louer, o_etapes = st.tabs(["Moi", "Budget", "Biens", "Acheter ou louer", "Étapes"])

# ---------------------------------------------------------------- Moi
with o_moi:
    st.caption("Tous les chiffres affichés au départ sont des exemples. Remplace-les par les tiens.")
    st.subheader("Mon apport le jour de l'achat")
    a, b = st.columns(2)
    sur = a.number_input("Épargne sûre aujourd'hui (€)", 0, value=6_000, step=500, help="Livret A, LDDS, LEP, PEL…")
    bourse = b.number_input("Bourse prévue pour l'achat (€)", 0, value=8_000, step=500,
                            help="Seulement ce que tu accepterais de vendre pour acheter.")
    v_sur = a.number_input("Versé par mois, épargne sûre (€)", 0, value=250, step=50)
    v_bourse = b.number_input("Versé par mois, bourse (€)", 0, value=150, step=50)
    annees = a.slider("J'achète dans (années)", 1, 8, 3)
    precaution = b.number_input("Épargne de précaution à garder (€)", 0, value=4_000, step=500)
    with st.expander("Rendements supposés"):
        a, b = st.columns(2)
        r_sur = a.number_input("Épargne sûre (% par an)", 0.0, 10.0, 1.5, 0.1)
        r_bourse = b.number_input("Bourse (% par an)", 0.0, 15.0, 6.0, 0.5)
        chute = st.slider("Chute de la bourse juste avant l'achat (%)", 0, 60, 30, 5)

    suite = C.projeter_apport(sur, bourse, v_sur, v_bourse, r_sur, r_bourse, annees * 12)
    fin_sur, fin_bourse = suite[-1]
    normal = max(0.0, fin_sur + fin_bourse - precaution)
    prudent = max(0.0, fin_sur + fin_bourse * (1 - chute / 100) - precaution)
    st.markdown("")
    a, b = st.columns(2)
    with a:
        chiffre("Apport si tout va bien", euros(normal), f"dans {annees} an{'s' if annees > 1 else ''}, précaution déduite")
    with b:
        chiffre(f"Apport si la bourse perd {chute} %", euros(prudent), f"soit {euros(normal - prudent)} de moins")
    choix = st.radio("Apport utilisé dans la suite", ["Prudent", "Si tout va bien"], horizontal=True)
    apport = prudent if choix == "Prudent" else normal

    st.subheader("Ma situation à ce moment-là")
    a, b = st.columns(2)
    revenus = a.number_input("Revenus nets par mois, avant impôt (€)", 0, value=2_500, step=50,
                             help="Pour tout le foyer, si vous achetez à deux.")
    credits = b.number_input("Autres crédits par mois (€)", 0, value=0, step=20)
    rfr = a.number_input("Revenu fiscal de référence (€)", 0, value=25_000, step=500,
                         help="Celui d'il y a deux ans, sur l'avis d'impôt. Il sert pour le PTZ.")
    foyer = b.number_input("Personnes dans le logement", 1, 8, 1)
    primo = a.checkbox("Pas propriétaire de mon logement depuis 2 ans", True)
    moins_35 = b.checkbox("Tous les emprunteurs ont moins de 35 ans", True)

    st.subheader("Mon prêt")
    a, b, c = st.columns(3)
    duree = a.selectbox("Durée (années)", [15, 20, 25], index=2)
    taux = b.number_input("Taux (%)", 0.0, 12.0, R.TAUX_MOYENS[duree], 0.05, key=f"taux_{duree}",
                          help="Moyenne de décembre 2026, hors assurance.")
    assurance = c.number_input("Assurance (%)", 0.0, 1.0, 0.15, 0.01, help="Par an, sur le montant emprunté.")

profil = dict(revenus=revenus, credits=credits, rfr=rfr, foyer=foyer, primo=primo, moins_35=moins_35,
              apport=apport, taux=taux, duree=duree, assurance=assurance)

# ---------------------------------------------------------------- Budget
with o_budget:
    m = C.prix_max(profil)
    chiffre("Je peux viser jusqu'à", euros(m["prix"]),
            f"dans l'ancien sans travaux, avec {euros(apport)} d'apport et {euros(m['mensualite'])} par mois sur {duree} ans")
    st.markdown("")
    reste = revenus - credits - m["mensualite"]
    st.markdown(f"À ce prix, il reste **{euros(reste)}** par mois pour tout le reste, avant l'impôt, la taxe foncière "
                "et les charges. C'est le maximum de la banque, pas forcément un budget confortable.")
    st.subheader("Si le taux ou la durée change")
    tx = [taux - 0.5, taux, taux + 0.5, taux + 1]
    tableau(["Taux"] + [f"{d} ans" for d in (15, 20, 25)],
            [[f"{t:.2f} %".replace(".", ",")] + [euros(C.prix_max(profil, max(t, 0), d)["prix"]) for d in (15, 20, 25)]
             for t in tx])
    st.caption("Prix maximal du bien, frais de notaire déjà comptés. Règle des banques : 35 % des revenus au plus, "
               "assurance comprise, sur 25 ans au plus.")

# ---------------------------------------------------------------- Biens
with o_biens:
    place = st.container()
    st.subheader("Modifier les biens")
    for bien in list(st.session_state.biens):
        i = bien["id"]
        with st.expander(bien["nom"] or "Sans nom"):
            bien["nom"] = st.text_input("Nom", bien["nom"], key=f"nom{i}")
            a, b = st.columns(2)
            bien["prix"] = a.number_input("Prix, agence comprise (€)", 1_000, value=bien["prix"], step=1_000, key=f"prix{i}")
            bien["travaux"] = b.number_input("Travaux (€)", 0, value=bien["travaux"], step=1_000, key=f"trav{i}")
            bien["type"] = a.selectbox("Type", R.TYPES, R.TYPES.index(bien["type"]), key=f"type{i}")
            bien["zone"] = b.selectbox("Zone PTZ", R.ZONES, R.ZONES.index(bien["zone"]), key=f"zone{i}",
                                       help="À chercher par commune sur service-public.gouv.fr.")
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
    loyer = a.number_input("Loyer d'un logement équivalent, charges comprises (€)", 0, value=750, step=10)
    placement = b.number_input("Rendement de mes placements (% par an)", 0.0, 15.0, 5.0, 0.5,
                               help="Après impôts et frais. C'est l'hypothèse qui change le plus le résultat.")
    with st.expander("Autres hypothèses"):
        a, b = st.columns(2)
        h = dict(loyer=loyer, placement=placement,
                 hausse_prix=a.number_input("Hausse des prix immobiliers (% par an)", -5.0, 10.0, 1.5, 0.5),
                 hausse_loyer=b.number_input("Hausse des loyers (% par an)", 0.0, 10.0, 1.5, 0.5),
                 inflation=a.number_input("Hausse des charges et taxes (% par an)", 0.0, 10.0, 2.0, 0.5),
                 entretien=b.number_input("Entretien (% du prix par an)", 0.0, 5.0, 0.7, 0.1),
                 frais_vente=a.number_input("Frais à la revente (%)", 0.0, 15.0, 5.0, 0.5),
                 travaux_recup=b.number_input("Travaux récupérés à la revente (%)", 0, 150, 70, 5))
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
            fait += st.checkbox(point, key=f"etape_{phase}_{n}")
    barre.progress(fait / total, f"{fait} étape{'s' if fait > 1 else ''} sur {total}")

st.divider()
st.caption("Estimations pour préparer le projet, pas une offre de prêt. Barèmes vérifiés le 30 décembre 2026 (`regles.py`).")
