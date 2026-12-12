
## Décision : seuil des petites formations (Membre 2)

- **Date** : 2026-12-07
- **Statut** : proposée, à valider par l'équipe
- **Décision** : une formation est dite « petite » si sa capacité est **inférieure à 10 places**
  (`flag_petite_formation`, voir ANO-01 dans `docs/anomalies.md`).
- **Ce qu'on fait** : ces lignes **ne sont pas supprimées**. Elles restent dans le tableau, mais sont
  exclues des moyennes et comparaisons de taux (filtre sur `flag_petite_formation` ; `masque_analyse` n'écarte que les copies exactes et les capacités invalides).
- **Pourquoi** : avec 2 ou 4 places, un seul admis en plus change le taux de plusieurs dizaines de points.
  Ces taux sont du bruit, pas un signal.
- **Volume** : 1 753 lignes sur 42 200 (4,15 %) ; par session : 569 (2023), 583 (2024), 601 (2025).
- **Alternatives écartées** : seuil à 5 (trop peu de lignes concernées, le bruit reste) ;
  tout supprimer (interdit : aucune suppression sans trace écrite).
- **À revoir si** : l'équipe préfère un autre seuil. Il se change à un seul endroit
  (`seuil_petites` dans `cleaning.nettoyer`).

