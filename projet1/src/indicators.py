"""Chargement et indicateurs du dashboard Parcoursup (sujet 3).

Les noms de colonnes Parcoursup changent d'une session a l'autre : on les
mappe ici vers des noms standard, au meme endroit pour tout le projet.
"""
from pathlib import Path

import numpy as np
import pandas as pd

# Noms standard utilises partout dans le projet
COLONNES_STANDARD = [
    "session", "filiere", "region", "statut", "capacite", "candidats", "propositions",
]

# A COMPLETER avec les vrais noms de colonnes de la table nettoyee (voir la notice
# du producteur). Cle = nom standard, valeur = nom dans votre fichier.
MAPPING_COLONNES = {
    "session": "session",
    "filiere": "filiere",
    "region": "region",
    "statut": "statut",
    "capacite": "capacite",
    "candidats": "candidats",
    "propositions": "propositions",
}


def charger_donnees(chemin: Path) -> pd.DataFrame:
    """Charge le CSV nettoye et renomme les colonnes vers les noms standard."""
    df = pd.read_csv(chemin)
    inverse = {source: standard for standard, source in MAPPING_COLONNES.items()}
    df = df.rename(columns=inverse)
    manquantes = [c for c in COLONNES_STANDARD if c not in df.columns]
    if manquantes:
        raise ValueError(f"Colonnes manquantes apres mapping : {manquantes}")
    return df[COLONNES_STANDARD]


def donnees_demo(graine: int = 42) -> pd.DataFrame:
    """Donnees FICTIVES pour faire tourner le dashboard avant d'avoir le vrai fichier."""
    rng = np.random.default_rng(graine)
    filieres = ["Licence", "BTS", "BUT", "CPGE", "Ecole d'ingenieurs", "Ecole de commerce"]
    regions = ["Ile-de-France", "Auvergne-Rhone-Alpes", "Occitanie", "Bretagne"]
    lignes = []
    for session in (2023, 2024, 2025):
        for filiere in filieres:
            for region in regions:
                for _ in range(40):
                    capacite = int(rng.integers(8, 200))
                    base = {"Licence": 3, "BTS": 5, "BUT": 8, "CPGE": 6,
                            "Ecole d'ingenieurs": 7, "Ecole de commerce": 5}[filiere]
                    hausse = 1 + 0.03 * (session - 2023)
                    candidats = int(capacite * rng.gamma(2.0, base / 2) * hausse)
                    propositions = int(min(candidats, capacite * rng.uniform(1.0, 2.5)))
                    lignes.append({
                        "session": session, "filiere": filiere, "region": region,
                        "statut": rng.choice(["Public", "Prive"]),
                        "capacite": capacite, "candidats": candidats,
                        "propositions": propositions,
                    })
    return pd.DataFrame(lignes)


def ajouter_tension(df: pd.DataFrame, seuil_places: int = 10) -> pd.DataFrame:
    """Ajoute 'tension' = candidats / places ; exclut les formations sous le seuil.

    Le seuil limite les ratios extremes des formations a tres petits effectifs.
    """
    df = df[df["capacite"] >= max(seuil_places, 1)].copy()
    df["tension"] = df["candidats"] / df["capacite"]
    return df


def tension_mediane(df: pd.DataFrame) -> float:
    """Mediane (et non moyenne) : robuste aux formations tres demandees."""
    return float(df["tension"].median()) if len(df) else float("nan")


def part_formations_tendues(df: pd.DataFrame, seuil_tension: float) -> float:
    """Part (%) des formations dont la tension depasse le seuil."""
    return float((df["tension"] > seuil_tension).mean() * 100) if len(df) else float("nan")


def ecart_tension(df: pd.DataFrame) -> float:
    """Tension mediane de la derniere session moins celle de la premiere."""
    par_session = df.groupby("session")["tension"].median().sort_index()
    if len(par_session) < 2:
        return float("nan")
    return float(par_session.iloc[-1] - par_session.iloc[0])


def taux_acces(df: pd.DataFrame) -> float:
    """Part (%) de candidats ayant recu une proposition, ponderee par les effectifs."""
    total = df["candidats"].sum()
    return float(df["propositions"].sum() / total * 100) if total else float("nan")


def tension_par_filiere(df: pd.DataFrame, top: int = 15) -> pd.DataFrame:
    """Tension mediane par filiere, triee decroissante, limitee aux 'top' premieres."""
    out = (df.groupby("filiere")["tension"].median().sort_values(ascending=False)
           .head(top).rename("tension_mediane").reset_index())
    return out


def evolution_tension(df: pd.DataFrame) -> pd.DataFrame:
    """Tension mediane par session et par filiere (pour les courbes)."""
    return (df.groupby(["session", "filiere"])["tension"].median()
            .rename("tension_mediane").reset_index())
