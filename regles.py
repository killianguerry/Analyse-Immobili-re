"""Règles et barèmes officiels, tous au même endroit : c'est le seul fichier à mettre à jour quand la loi change.

Vérifié le 30 décembre 2026.
"""
# --- Banque (Haut Conseil de stabilité financière) ---
EFFORT_MAX = 0.35            # mensualités, assurance comprise / revenus nets avant impôt
DUREE_MAX = 25

# --- Impôt sur les gains (part des gains, taux 2026) ---
IMPOT_PEA = 0.186            # prélèvements sociaux seuls : PEA de plus de 5 ans, épargne salariale
IMPOT_PLEIN = 0.314          # compte-titres, crypto, PEA de moins de 5 ans

# --- Taux moyens de décembre 2026, hors assurance (valeurs de départ, modifiables dans l'appli) ---
TAUX_MOYENS = {15: 3.60, 20: 3.80, 25: 3.90}

# --- Frais de notaire ---
EMOLUMENTS = [(6_500, 0.03870), (17_000, 0.01596), (60_000, 0.01064), (float("inf"), 0.00799)]
DROITS_ANCIEN = 0.0580665    # taux primo-accédant : la hausse votée depuis 2025 ne s'applique pas
DROITS_NEUF = 0.00715        # sur le prix hors taxes
SECURITE_IMMO = 0.001
DEBOURS = 1_000              # estimation

# --- Frais du prêt (estimations) ---
GARANTIE = 0.012             # part du montant emprunté
FRAIS_DOSSIER = 1_000

# --- Prêt à taux zéro (PTZ). Listes : foyer de 1, 2, 3, 4, 5 personnes ---
ZONES = ["A bis / A", "B1", "B2", "C"]
TYPES = ["Appartement ancien", "Maison ancienne", "Appartement neuf", "Maison neuve"]
COEF_FOYER = [1, 1.5, 1.8, 2.1, 2.4]
PTZ_TRANCHES = {             # revenu / coefficient : haut des tranches 1 à 4 (tranche 4 = plafond)
    "A bis / A": [25_000, 31_000, 37_000, 49_000],
    "B1": [21_500, 26_000, 30_000, 34_500],
    "B2": [18_000, 22_500, 27_000, 31_500],
    "C": [15_000, 19_500, 24_000, 28_500],
}
PTZ_COUT_MAX = {
    "A bis / A": [150_000, 225_000, 270_000, 315_000, 360_000],
    "B1": [135_000, 202_500, 243_000, 283_500, 324_000],
    "B2": [110_000, 165_000, 198_000, 231_000, 264_000],
    "C": [100_000, 150_000, 180_000, 210_000, 240_000],
}
PTZ_QUOTITE = [0.50, 0.40, 0.40, 0.20]
PTZ_QUOTITE_MAISON_NEUVE = [0.30, 0.20, 0.20, 0.10]
PTZ_DUREE = [(25, 10), (20, 8), (15, 2), (10, 0)]   # (durée totale, années sans rien rembourser)
PTZ_PART_TRAVAUX = 0.25

# Budget 2027 : PTZ dans l'ancien en zones A et B1 si tous les emprunteurs ont moins de 35 ans
# (offres à partir du 1er avril 2027). Voté le 18/12/2026, Conseil constitutionnel saisi le 21/12.
# Passer à True quand la loi est publiée au Journal officiel.
PTZ_ANCIEN_JEUNES_PUBLIE = False
