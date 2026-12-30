"""Vérifications : python test_calculs.py"""
import calculs as C

PROFIL = dict(foyer=1, revenus=2500, credits=0, rfr=24000, primo=True, moins_35=True, apport=25000,
              taux=3.8, duree=25, assurance=0.2)
BIEN = dict(zone="B2", type="Appartement ancien", prix=120000, travaux=0, taxe_fonciere=900, charges=60)


def proche(a, b, tol):
    assert abs(a - b) <= tol, (a, b)


proche(C.mensualite(200000, 3.78, 20), 1189, 1)      # chiffre publié par un courtier
proche(C.mensualite(200000, 3.91, 25), 1046, 1)
proche(C.frais_notaire(200000, False), 11613 + 200 + 1000 + 1.2 * 1995.23, 2)
assert C.ptz(BIEN, PROFIL)["montant"] == 0           # pas de travaux
renove = {**BIEN, "prix": 80000, "travaux": 30000}
proche(C.ptz(renove, PROFIL)["montant"], 44000, 0.01)          # tranche 3 : 40 % de 110 000
assert C.ptz({**renove, "zone": "B1"}, PROFIL)["montant"] == 0  # loi pas encore publiée
assert C.ptz(renove, {**PROFIL, "rfr": 40000})["montant"] == 0
# Au prix maximal, le taux d'effort tombe pile sur 35 %
m = C.prix_max(PROFIL)
proche(C.financer({**BIEN, "prix": m["prix"]}, PROFIL)["effort"], 0.35, 0.0005)
# Budget équilibré : coût total = apport + emprunt
f = C.financer(BIEN, PROFIL)
proche(f["cout_total"], PROFIL["apport"] + f["emprunt"], 0.01)
# La dette est bien remboursée à la fin : même valeur nette que le bien + l'épargne
h = dict(placement=0, loyer=0, hausse_loyer=0, inflation=0, hausse_prix=0, entretien=0, frais_vente=0, travaux_recup=100)
proche(C.acheter_ou_louer(BIEN, PROFIL, h)[-1]["acheter"], BIEN["prix"], 1)
# Avec un PTZ lissé aussi, les deux prêts sont soldés à la fin
for revenu in (10000, 24000, 30000):
    proche(C.acheter_ou_louer(renove, {**PROFIL, "rfr": revenu}, h)[-1]["acheter"], 110000, 1)
# « Les frais seulement » : le prix du bien est alors égal au prêt
seul = C.prix_max({**PROFIL, "apport": 0})["emprunt"]
proche(C.prix_max({**PROFIL, "apport": C.frais_achat(seul)})["prix"], seul, 1)
# Rester investi : perdant sous l'équilibre, gagnant au-dessus
e = C.rendement_equilibre(PROFIL)
assert C.rester_investi(1000, PROFIL, e - 0.5) < 0 < C.rester_investi(1000, PROFIL, e + 0.5)
assert C.net_impot(100, 120, 0.3) == 100
print("Tous les calculs sont bons.")
