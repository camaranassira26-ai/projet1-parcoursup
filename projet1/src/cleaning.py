"""Nettoyage, typage et profil du jeu de données Parcoursup."""
import re
import unicodedata
from pathlib import Path

import pandas as pd


def normaliser_nom_colonne(nom: str) -> str:
    """'Capacité de l'établissement' -> 'capacite_de_l_etablissement'."""
    sans_accent = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", sans_accent.lower()).strip("_")


def lire_session(chemin: Path, session: int, separateur: str = ";") -> pd.DataFrame:
    """Lit une table brute, normalise les noms de colonnes et ajoute 'session'.

    Le séparateur et l'encodage varient selon les fichiers : à vérifier au premier chargement.
    """
    df = pd.read_csv(chemin, sep=separateur, low_memory=False)
    df.columns = [normaliser_nom_colonne(c) for c in df.columns]
    df["session"] = session
    return df


def empiler_sessions(tables: list[pd.DataFrame]) -> pd.DataFrame:
    """Empile les sessions ; les colonnes absentes d'une session deviennent NaN.

    Comparez les colonnes de chaque session avant : les renommages sont à tracer
    dans docs/anomalies.md.
    """
    return pd.concat(tables, ignore_index=True, sort=False)


def colonnes_non_communes(tables: dict[int, pd.DataFrame]) -> pd.DataFrame:
    """Liste, par colonne, les sessions où elle est présente (aide à repérer les renommages)."""
    toutes = sorted({c for t in tables.values() for c in t.columns})
    lignes = [{"colonne": c, **{s: c in t.columns for s, t in tables.items()}} for c in toutes]
    out = pd.DataFrame(lignes)
    sessions = list(tables)
    return out[~out[sessions].all(axis=1)].reset_index(drop=True)


def convertir_numerique(df: pd.DataFrame, colonnes: list[str]) -> pd.DataFrame:
    """Convertit en numérique (virgule décimale acceptée) ; invalides -> NaN."""
    df = df.copy()
    for c in colonnes:
        df[c] = pd.to_numeric(df[c].astype(str).str.replace(",", ".", regex=False), errors="coerce")
    return df


def supprimer_doublons_exacts(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Supprime les doublons exacts et renvoie le nombre de lignes retirées (à journaliser)."""
    avant = len(df)
    df = df.drop_duplicates()
    return df, avant - len(df)


def profil_jeu_donnees(df: pd.DataFrame) -> pd.DataFrame:
    """Profil par colonne : type, % de valeurs manquantes, cardinalité (EF-02)."""
    return pd.DataFrame({
        "type": df.dtypes.astype(str),
        "pct_manquants": (df.isna().mean() * 100).round(1),
        "valeurs_distinctes": df.nunique(),
    }).sort_values("pct_manquants", ascending=False)
