# Le Chez-moi

Application Streamlit pour préparer l'achat de ma résidence principale. Le fil rouge est la capacité d'emprunt :
elle ouvre l'application, et sert ensuite à juger les communes et les biens. Toutes les saisies sont dans « Mes chiffres ».

- `app.py` : l'affichage
- `calculs.py` : les calculs (prêt, notaire, PTZ, acheter ou louer)
- `marche.py` : prix au m² (ventes réelles DVF), communes accessibles selon le temps de trajet, zones PTZ, adresses, liens vers les annonces
- `sauvegarde.py` : enregistrement du projet
- `regles.py` : les barèmes officiels, à mettre à jour quand la loi change
- `test_calculs.py` : vérifie les calculs (`python test_calculs.py`), `test_marche.py` : vérifie la lecture des ventes

## Lancer

Sur Streamlit Cloud : choisir ce dépôt et `app.py`. En local : `pip install -r requirements.txt` puis `streamlit run app.py`.

## Garder mes données (une seule fois)

Le code est public, mes chiffres sont dans un dépôt privé à part : `Donn-es-perso`, fichier `chez-moi.json`.

1. GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token.
2. Repository access : « Only select repositories » → Donn-es-perso.
   Permissions → Repository permissions → Contents : « Read and write ».
3. Streamlit Cloud → ton appli → Settings → Secrets, colle ces trois lignes avec ton jeton et un mot de passe de ton choix :
   ```
   [github]
   token = "github_pat_..."
   mot_de_passe = "..."
   ```
L'application demande alors le mot de passe à l'ouverture. Tant qu'il manque l'un des deux, elle n'affiche que des exemples.
Le jeton et le mot de passe ne se mettent jamais dans le code.

## À savoir

- Les chiffres du code sont des exemples. Les vrais se saisissent dans l'application.
- PTZ dans l'ancien pour les moins de 35 ans en zones A et B1 : voté, pas encore publié au 30 décembre 2026.
  Une fois la loi au Journal officiel, passer `PTZ_ANCIEN_JEUNES_PUBLIE` à `True` dans `regles.py` et vérifier les plafonds.
