"""Correspondance entre les noms de colonnes officiels Parcoursup et les noms courts du projet.

Vérifié sur fr-esr-parcoursup.csv (session la plus récente, 118 colonnes).
Les autres sessions peuvent avoir des noms légèrement différents : compléter RENOMMAGE
si une colonne manque après le renommage (voir colonnes_manquantes()).
Attention : les apostrophes sont souvent typographiques (’) et non droites (').
"""

import pandas as pd

RENOMMAGE = {
    # Identification et territoire
    "Session": "session",
    "Statut de l’établissement de la filière de formation (public, privé…)": "statut",
    "Code UAI de l'établissement": "code_uai",
    "Établissement": "etablissement",
    "Code départemental de l’établissement": "code_departement",
    "Département de l’établissement": "departement",
    "Région de l’établissement": "region",
    "Académie de l’établissement": "academie",
    "Commune de l’établissement": "commune",
    "cod_aff_form": "code_formation",
    # Formation
    "Sélectivité": "selectivite",
    "Filière de formation très agrégée": "filiere_agregee",
    "Filière de formation": "filiere",
    "Filière de formation détaillée": "filiere_detaillee",
    # Volumes
    "Capacité de l’établissement par formation": "capacite",
    "Effectif total des candidats pour une formation": "nb_candidats",
    "Effectif total des candidats en phase principale": "nb_candidats_pp",
    (
        "Effectif total des candidats ayant reçu une proposition d’admission "
        "de la part de l’établissement"
    ): "nb_propositions",
    "Effectif total des candidats ayant accepté la proposition de l’établissement (admis)":
        "nb_admis",
    # Profil des admis (en %)
    "% d’admis dont filles": "pct_admis_femmes",
    "% d’admis néo bacheliers boursiers": "pct_admis_boursiers",
    "% d’admis néo bacheliers généraux": "pct_admis_bac_general",
    "% d’admis néo bacheliers technologiques": "pct_admis_bac_techno",
    "% d’admis néo bacheliers professionnels": "pct_admis_bac_pro",
    "% d’admis néo bacheliers avec mention Très Bien au bac": "pct_admis_mention_tb",
    "% d’admis néo bacheliers avec mention Très Bien avec félicitations au bac":
        "pct_admis_mention_tbf",
    # Sélectivité fournie par le ministère (non recalculable, voir note méthodologique)
    "Taux d’accès": "taux_acces",
    "Rang du dernier appelé du groupe 1": "rang_dernier_appele_g1",
}


def renommer(df: pd.DataFrame) -> pd.DataFrame:
    """Garde uniquement les colonnes utiles et leur donne un nom court."""
    presentes = [c for c in RENOMMAGE if c in df.columns]
    out = df[presentes].rename(columns=RENOMMAGE)
    # Le statut a plusieurs modalités privées (sous contrat, hors contrat...) : on les regroupe
    # pour pouvoir comparer public / privé dans l'hypothèse H1.
    if "statut" in out.columns:
        est_public = out["statut"].str.lower().str.startswith("public")
        out["statut_simplifie"] = est_public.map({True: "Public", False: "Privé"})
    return out


def colonnes_manquantes(df: pd.DataFrame) -> list[str]:
    """Liste les colonnes attendues absentes du fichier (utile pour les autres sessions)."""
    return [c for c in RENOMMAGE if c not in df.columns]
