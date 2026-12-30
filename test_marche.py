"""Vérifications sans internet : python test_marche.py"""
import pandas as pd
import marche as M


def ligne(vente, prix, type_local, surface, nature="Vente", culture=None, lot=None, pieces=2):
    return dict(id_mutation=vente, date_mutation="2025-05-02", nature_mutation=nature, valeur_fonciere=str(prix),
                adresse_numero="12.0", adresse_nom_voie="RUE DU PORT", type_local=type_local, surface_reelle_bati=surface and str(surface),
                nombre_pieces_principales=str(pieces), nature_culture=culture, surface_terrain="100", lot1_numero=lot,
                longitude="-1.15", latitude="46.16")


v = M.nettoyer_ventes(pd.DataFrame([
    ligne("a", 200000, "Appartement", 50), ligne("a", 200000, "Dépendance", None),        # 4 000 €/m², cave comprise
    ligne("b", 300000, "Maison", 100, culture="sols"), ligne("b", 300000, "Maison", 100, culture="jardins"),  # répétée
    ligne("c", 500000, "Appartement", 50, lot="1"), ligne("c", 500000, "Appartement", 60, lot="2"),   # deux logements
    ligne("d", 200000, "Appartement", 50, nature="Echange"),
    ligne("e", 200000, "Appartement", 50), ligne("e", 200000, "Local industriel. commercial ou assimilé", 80),
    ligne("f", 1, "Appartement", 50),                                                      # prix symbolique
]))
assert v["prix_m2"].tolist() == [4000, 3000], v
assert v["adresse"][0] == "12 Rue Du Port"
assert M.mediane(v, "Appartement") == (None, 1)
for texte in ("CODGEO;LIBGEO;DEP;Zonage\n01004;Ambérieu;01;B1\n75056;Paris;75;Abis\n2A004;Ajaccio;2A;A\n17300;La Rochelle;17;B1\n",
              "Région,DEP,Code Insee,Commune,Zone en vigueur depuis\n84,01,1004,Ambérieu,B1\n11,75,75056,Paris,A bis\n94,2A,2A004,Ajaccio,A\n"):
    z = M.lire_zones(texte.encode("latin-1"))
    assert z["01004"] == "B1" and z["75056"] == z["2A004"] == "A bis / A", z
assert M.liens_annonces("L'Houmeau", "17137", "Maison", 182_345)[0][1].endswith("/l-houmeau-17137/maison?prix-max=182000")
assert round(M.distance_km(2.35, 48.85, 4.85, 45.75)) in range(385, 400)
print("Lecture du marché : tout est bon.")
