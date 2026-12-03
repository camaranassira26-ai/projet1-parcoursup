# Parcoursup : tension et profil des admis

## Contexte
Projet 1 (UE01, DIA2, HETIC), cahier des charges CDC-DIA2-UE01-2026.
Commanditaire (fictif) : réseau régional d'information et d'orientation des lycéens.
Question posée : « Quelles formations sont vraiment sélectives, et qui y est admis ? »
Sujet retenu : annexe A, n° 3 (Orientation post-bac).

## Questions analytiques
À valider (voir `docs/questions.md`) :
1. Quelles filières ont le plus de candidats par place, et comment cela évolue-t-il entre sessions ?
2. Comment la tension varie-t-elle selon les territoires et selon le statut (public/privé) ?
3. Quel est le profil des admis (type de bac, boursiers) selon la filière ?

## Données
- Source : Parcoursup, « vœux de poursuite d'études et réponses des établissements »
- Producteur : ministère de l'Enseignement supérieur
- Licence : Licence Ouverte Etalab 2.0
- URL, date de téléchargement : voir `data/raw/telechargements.csv` (généré par `src/download.py`)
- Périmètre retenu : À COMPLÉTER (France entière ou une région, au moins 3 sessions)
- Date de dernière mise à jour du producteur : À COMPLÉTER

## Installation
```
python -m venv .venv
source .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```
Python 3.11 ou supérieur.

## Reproduire l'analyse
1. Télécharger les données : `python src/download.py`
2. Exécuter `notebooks/01_exploration.ipynb`
3. Lancer le tableau de bord : `streamlit run app/dashboard.py`

Sans fichier dans `data/processed/parcoursup.csv`, le dashboard affiche des données fictives (bandeau d'alerte).

## Résultats principaux
À COMPLÉTER (3 à 5 constats, une phrase chacun).

## Limites
- Les colonnes changent d'une session à l'autre : harmonisation documentée dans `docs/anomalies.md`.
- Les formations à très petits effectifs donnent des taux extrêmes : seuil appliqué et justifié.
- Certains indicateurs ne sont pas recalculables selon la note du producteur.
- Analyse descriptive : aucune conclusion causale.

## Équipe
| Nom | Rôle | GitHub |
|---|---|---|
| À COMPLÉTER | Chef de projet | |
