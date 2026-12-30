"""Tous les calculs, sans rien d'affiché : on peut les tester séparément (test_calculs.py)."""
import regles as R


def est_ancien(bien: dict) -> bool:
    return "ancien" in bien["type"]


def mensualite(capital: float, taux: float, annees: int) -> float:
    """Mensualité hors assurance. taux en % par an."""
    if capital <= 0:
        return 0.0
    t, n = taux / 1200, annees * 12
    return capital / n if t == 0 else capital * t / (1 - (1 + t) ** -n)


def frais_notaire(prix: float, neuf: bool) -> float:
    base = prix / 1.2 if neuf else prix
    emoluments, bas = 0.0, 0.0
    for haut, taux in R.EMOLUMENTS:
        emoluments += max(0.0, min(base, haut) - bas) * taux
        bas = haut
    droits = R.DROITS_NEUF if neuf else R.DROITS_ANCIEN
    return emoluments * 1.2 + base * (droits + R.SECURITE_IMMO) + R.DEBOURS


def ptz(bien: dict, profil: dict) -> dict:
    """{montant, duree, differe, raison} ; montant = 0 si le bien ou le foyer n'y a pas droit."""
    def non(raison):
        return {"montant": 0.0, "duree": 0, "differe": 0, "raison": raison}

    zone, foyer = bien["zone"], min(profil["foyer"], 5) - 1
    cout = bien["prix"] + bien["travaux"]
    note = ""
    if not profil["primo"]:
        return non("réservé aux primo-accédants")
    if est_ancien(bien):
        if cout <= 0 or bien["travaux"] / cout < R.PTZ_PART_TRAVAUX:
            mini = bien["prix"] * R.PTZ_PART_TRAVAUX / (1 - R.PTZ_PART_TRAVAUX)
            return non("dans l'ancien, il faut au moins " + f"{mini:,.0f}".replace(",", "\u202f") + " € de travaux")
        if zone in ("A bis / A", "B1"):
            if not profil["moins_35"]:
                return non("ancien en zone A ou B1 : réservé aux moins de 35 ans")
            if not R.PTZ_ANCIEN_JEUNES_PUBLIE:
                return non("possible dès avril 2027 pour les moins de 35 ans, si la loi est publiée")
        note = " (classe énergie D minimum après travaux)"
    revenu = max(profil["rfr"], cout / 9) / R.COEF_FOYER[foyer]
    tranche = next((i for i, haut in enumerate(R.PTZ_TRANCHES[zone]) if revenu <= haut), None)
    if tranche is None:
        return non("revenus ou prix au-dessus du plafond de la zone")
    quotites = R.PTZ_QUOTITE_MAISON_NEUVE if bien["type"] == "Maison neuve" else R.PTZ_QUOTITE
    duree, differe = R.PTZ_DUREE[tranche]
    return {"montant": quotites[tranche] * min(cout, R.PTZ_COUT_MAX[zone][foyer]),
            "duree": duree, "differe": differe, "raison": f"tranche {tranche + 1}{note}"}


def financer(bien: dict, profil: dict) -> dict:
    """Plan de financement complet d'un bien."""
    notaire = frais_notaire(bien["prix"], not est_ancien(bien))
    hors_pret = bien["prix"] + bien["travaux"] + notaire
    besoin = hors_pret - profil["apport"]
    emprunt = (besoin + R.FRAIS_DOSSIER) / (1 - R.GARANTIE) if besoin > 0 else 0.0
    p = ptz(bien, profil)
    p["montant"] = min(p["montant"], emprunt / 2)      # le PTZ ne peut pas dépasser les autres prêts
    principal = emprunt - p["montant"]
    echeance_ptz = p["montant"] / ((p["duree"] - p["differe"]) * 12) if p["montant"] else 0.0
    # Lissage : le prêt principal baisse quand le PTZ se rembourse, pour une mensualité totale constante
    t, n = profil["taux"] / 1200, profil["duree"] * 12
    part_ptz = sum(echeance_ptz / (1 + t) ** m for m in range(p["differe"] * 12 + 1, min(p["duree"] * 12, n) + 1))
    lissee = mensualite(principal + part_ptz, profil["taux"], profil["duree"])
    assurance = emprunt * profil["assurance"] / 1200
    total = lissee + assurance
    charges = bien["taxe_fonciere"] / 12 + bien["charges"]
    return {"notaire": notaire, "frais_pret": emprunt - besoin if besoin > 0 else 0.0, "emprunt": emprunt,
            "cout_total": hors_pret + (emprunt - besoin if besoin > 0 else 0.0), "ptz": p, "principal": principal,
            "mensualite": total, "lissee": lissee, "echeance_ptz": echeance_ptz,
            "assurance": assurance, "charges": charges, "par_mois": total + charges,
            "effort": (total + profil["credits"]) / profil["revenus"] if profil["revenus"] else float("inf")}


def prix_max(profil: dict, taux: float | None = None, duree: int | None = None) -> dict:
    """Prix maximal d'un bien ancien sans travaux ni PTZ, à 35 % d'effort."""
    taux, duree = profil["taux"] if taux is None else taux, duree or profil["duree"]
    dispo = max(0.0, profil["revenus"] * R.EFFORT_MAX - profil["credits"])
    emprunt = dispo / (mensualite(1, taux, duree) + profil["assurance"] / 1200)
    net = emprunt * (1 - R.GARANTIE) - R.FRAIS_DOSSIER if emprunt else 0.0
    enveloppe, bas, haut = max(0.0, net) + profil["apport"], 0.0, max(0.0, net) + profil["apport"]
    for _ in range(50):
        milieu = (bas + haut) / 2
        bas, haut = (milieu, haut) if milieu + frais_notaire(milieu, False) <= enveloppe else (bas, milieu)
    return {"prix": bas, "emprunt": emprunt, "mensualite": dispo}


def frais_achat(prix: float) -> float:
    """Notaire, garantie et dossier pour un bien ancien payé `prix` avec un prêt du même montant."""
    return frais_notaire(prix, False) + prix * R.GARANTIE + R.FRAIS_DOSSIER


def projeter(valeur: float, par_mois: float, rendement: float, mois: int) -> float:
    """Valeur d'un compte dans `mois` mois. rendement en % par an."""
    g = (1 + rendement / 100) ** (1 / 12)
    for _ in range(mois):
        valeur = valeur * g + par_mois
    return valeur


def net_impot(valeur: float, verse: float, impot: float) -> float:
    """Ce qui reste après l'impôt sur les gains."""
    return valeur - impot * max(0.0, valeur - verse)


def rester_investi(montant: float, profil: dict, rendement: float) -> float:
    """Gain (ou perte) à la fin du prêt si `montant` reste en bourse au lieu de servir d'apport.

    En apport, il aurait réduit la mensualité : on compare avec cette économie placée chaque mois au même rendement.
    """
    emprunt, n = montant / (1 - R.GARANTIE), profil["duree"] * 12
    economie = mensualite(emprunt, profil["taux"], profil["duree"]) + emprunt * profil["assurance"] / 1200
    garde = net_impot(projeter(montant, 0, rendement, n), montant, R.IMPOT_PEA)
    apport = net_impot(projeter(0, economie, rendement, n), economie * n, R.IMPOT_PEA)
    return garde - apport


def rendement_equilibre(profil: dict) -> float:
    """Rendement annuel (%) à partir duquel rester investi rapporte plus que mettre l'argent en apport."""
    bas, haut = 0.0, 30.0
    for _ in range(40):
        milieu = (bas + haut) / 2
        bas, haut = (bas, milieu) if rester_investi(10_000, profil, milieu) > 0 else (milieu, haut)
    return haut


def acheter_ou_louer(bien: dict, profil: dict, h: dict, annees: int = 25) -> list[dict]:
    """Patrimoine de l'acheteur et du locataire, année par année.

    Les deux partent du même apport et dépensent la même somme chaque mois : celui qui paie le moins
    pour se loger place la différence au rendement h["placement"].
    """
    f, p = financer(bien, profil), profil
    g = (1 + h["placement"] / 100) ** (1 / 12)
    apport_utilise = f["cout_total"] - f["emprunt"]
    placement_a, placement_l = p["apport"] - apport_utilise, p["apport"]
    dette, dette_ptz, t = f["principal"], f["ptz"]["montant"], p["taux"] / 1200
    # Les travaux ne sont pas tous récupérés à la revente
    valeur0 = bien["prix"] + bien["travaux"] * h["travaux_recup"] / 100
    suite = [{"annee": 0, "acheter": valeur0 * (1 - h["frais_vente"] / 100) - f["emprunt"] + placement_a,
              "louer": placement_l}]
    for m in range(annees * 12):
        an = m // 12
        inflation = (1 + h["inflation"] / 100) ** an
        ptz_du_mois = f["echeance_ptz"] if f["ptz"]["differe"] * 12 <= m < f["ptz"]["duree"] * 12 else 0.0
        dette_ptz = max(0.0, dette_ptz - ptz_du_mois)
        pret = ptz_du_mois
        if m < p["duree"] * 12:
            pret = f["lissee"] + f["assurance"]
            dette = max(0.0, dette * (1 + t) - (f["lissee"] - ptz_du_mois))
        cout_a = pret + (f["charges"] + bien["prix"] * h["entretien"] / 1200) * inflation
        cout_l = h["loyer"] * (1 + h["hausse_loyer"] / 100) ** an
        placement_a = placement_a * g + max(0.0, cout_l - cout_a)
        placement_l = placement_l * g + max(0.0, cout_a - cout_l)
        if (m + 1) % 12 == 0:
            valeur = valeur0 * (1 + h["hausse_prix"] / 100) ** (an + 1)
            suite.append({"annee": an + 1, "louer": placement_l,
                          "acheter": valeur * (1 - h["frais_vente"] / 100) - dette - dette_ptz + placement_a})
    return suite
