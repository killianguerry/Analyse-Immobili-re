# Mon futur chez-moi

Application Streamlit pour préparer l'achat de ma résidence principale : apport, budget, comparaison de biens,
acheter ou louer, étapes.

- `app.py` : l'affichage
- `calculs.py` : les calculs (prêt, notaire, PTZ, acheter ou louer)
- `regles.py` : les barèmes officiels, à mettre à jour quand la loi change
- `test_calculs.py` : vérifie les calculs (`python test_calculs.py`)

## Lancer

Sur Streamlit Cloud : choisir ce dépôt et `app.py`. En local : `pip install -r requirements.txt` puis `streamlit run app.py`.

## À savoir

- Les chiffres du code sont des exemples. Les vrais se saisissent dans l'application et ne sont pas encore enregistrés.
- PTZ dans l'ancien pour les moins de 35 ans en zones A et B1 : voté, pas encore publié au 30 décembre 2026.
  Une fois la loi au Journal officiel, passer `PTZ_ANCIEN_JEUNES_PUBLIE` à `True` dans `regles.py` et vérifier les plafonds.
