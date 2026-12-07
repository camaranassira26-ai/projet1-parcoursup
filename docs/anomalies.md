# Journal des anomalies (Membre 2, qualité des données)

Principe : aucune ligne n'est supprimée sans trace écrite. Les anomalies sont signalées
par des colonnes `flag_*` (src/cleaning.py). Les chiffres portent sur les 3 sessions empilées
(2023 + 2024 + 2025 = 42 200 lignes, produites par `python -m src.loading`).

## Synthèse

| ID | Anomalie | Lignes | Part | 2023 / 2024 / 2025 | Décision |
|----|----------|-------:|-----:|--------------------|----------|
| ANO-01 | Petites formations (capacité < 10) | 1 753 | 4,15 % | 569 / 583 / 601 | Signalée, exclue des moyennes de taux |
| ANO-02 | Capacité = 0 | 7 | 0,02 % | 2 / 1 / 4 | Signalée, exclue des ratios |
| ANO-03 | Admis > capacité | 5 356 | 12,69 % | 1 513 / 1 902 / 1 941 | Conservée, signalée, cause à vérifier |
| ANO-04 | Taux d'accès manquant | 234 | 0,55 % | 128 / 91 / 15 | Conservée, exclue des calculs de taux |
| ANO-05 | Taux d'accès = 0 | 41 | 0,10 % | 0 / 0 / 41 | Conservée, signalée (2025 uniquement) |
| ANO-06 | Admis = 0 | 482 | 1,14 % | 138 / 165 / 179 | Conservée, signalée, manquant déguisé possible |
| ANO-07 | Valeurs aberrantes (IQR) | 3 619 | 8,58 % | non détaillé | Signal seulement, jamais supprimée |

## Détail

### ANO-01 : petites formations
- **Description** : formations avec moins de 10 places.
- **Détection** : `flag_small_formations(df, seuil=10)`, colonne `capacite < 10`.
- **Exemple** : Université de Bourgogne, site de Nevers, 2023 : capacité 2, 1 414 candidats.
- **Cause probable** : formations réelles mais très petites, leurs taux sont instables (2 places = un taux peut sauter de 50 points).
- **Décision** : on garde la ligne, mais on l'exclut des moyennes de taux (seuil à valider en équipe dans `docs/decisions.md`).
- **Impact** : 4,15 % des lignes ; sans cette règle, la moyenne des taux serait tirée par du bruit.

### ANO-02 : capacité = 0
- **Description** : capacité nulle alors que la formation a des candidats.
- **Exemple** : ENVSN (code 39623, 2023) : capacité 0, 11 candidats, taux d'accès 9 %.
- **Cause probable** : capacité non communiquée, codée 0.
- **Décision** : ligne conservée, exclue de tout calcul qui divise par la capacité (`ratio_candidats_place`).
- **Impact** : 7 lignes, négligeable en volume.

### ANO-03 : admis supérieurs à la capacité
- **Description** : `nb_admis > capacite`.
- **Exemple** : IUT de Metz, 2023 : capacité 158, admis 172.
- **Cause probable (hypothèse, non vérifiée)** : la capacité serait un objectif de places, et les formations peuvent admettre davantage ; à confirmer dans la note méthodologique Parcoursup.
- **Décision** : on ne corrige rien et on ne supprime rien. Ligne signalée, citée comme limite dans le dashboard (onglet Limites).
- **Impact** : 12,69 % des lignes, en hausse chaque année (1 513, puis 1 902, puis 1 941).

### ANO-04 : taux d'accès manquant
- **Description** : `taux_acces` vide.
- **Exemple** : Université Paris 8, 2023 : plusieurs formations avec 0 candidat et taux vide.
- **Cause probable** : taux non calculable quand il n'y a pas de candidat. Forte baisse de 2023 à 2025 (128, 91, puis 15) : changement de publication à noter.
- **Décision** : le taux est fourni par le ministère et n'est pas recalculable ; la ligne reste, mais est exclue des calculs de taux.

### ANO-05 : taux d'accès = 0
- **Description** : taux d'accès égal à 0 %, uniquement en 2025.
- **Exemple** : Université de Versailles-Saint-Quentin, 2025 : 118 candidats, 0 admis.
- **Cause probable** : formation sans admis cette année-là, ou valeur non remplie ; à distinguer, ce que les données ne permettent pas.
- **Décision** : conservée et signalée.

### ANO-06 : admis = 0 (manquant déguisé possible)
- **Description** : `nb_admis = 0` alors que le taux d'accès est élevé.
- **Exemple** : INALCO, 2023 : capacité 10, 0 admis, taux d'accès 100 %. Incohérent.
- **Cause probable** : zéro utilisé à la place d'une valeur absente (manquant déguisé).
- **Décision** : conservée, signalée, et à traiter comme valeur inconnue dans les calculs qui utilisent `nb_admis`.
- **Impact** : 482 lignes (1,14 %), en hausse chaque année.

### ANO-07 : valeurs aberrantes (IQR)
- **Détection** : `bornes_iqr` / `flag_aberrantes` (règle de Tukey, 1,5 x IQR).
- **Volume** : 3 619 lignes (8,58 %). Pourcentages hors domaine (hors 0-100) : 0.
- **Décision** : signal seulement. Une valeur extrême n'est pas une erreur (une grande université a légitimement une grande capacité). Rien n'est supprimé.

## Suivi des 6 contrôles obligatoires

| Contrôle | Fait ? | Où |
|----------|--------|----|
| Types (département en texte, nombres) | Oui | `fix_types`, 0 valeur perdue à la conversion ; codes `01`, `2A`, `971` conservés |
| Manquants et valeurs déguisées | Oui | ANO-04, ANO-05, ANO-06 |
| Doublons | Oui | 0 doublon exact, 0 doublon fonctionnel (`flag_doublon_exact`, `flag_doublon_fonctionnel`) |
| Valeurs aberrantes | Oui | ANO-02, ANO-03, ANO-07 |
| Cohérence entre colonnes | Oui | ANO-03, ANO-06 |
| Couverture et rupture de série | Oui pour les colonnes | Aucune colonne absente sur 2023, 2024, 2025 ; couverture par région à compléter |

