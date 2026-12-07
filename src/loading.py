"""Chargement et empilement des sessions Parcoursup.

Lance depuis la racine du dépôt :  python -m src.loading
Produit data/processed/parcoursup.parquet (sessions empilées, noms courts, types corrigés).
"""
from pathlib import Path

import pandas as pd

from src import cleaning, colonnes

RACINE = Path(__file__).resolve().parents[1]
DOSSIER_RAW = RACINE / "data" / "raw"
SORTIE = RACINE / "data" / "processed" / "parcoursup.parquet"
MOTIFS = ("fr-esr-parcoursup*.csv", "parcoursup_*.csv")


def lister_fichiers(dossier: Path = DOSSIER_RAW) -> list[Path]:
    """Fichiers CSV de sessions : l'un ou l'autre des deux motifs de nom."""
    trouves = {f for motif in MOTIFS for f in dossier.glob(motif)}
    return sorted(trouves)


def charger_sessions(dossier: Path = DOSSIER_RAW) -> pd.DataFrame:
    """Lit chaque CSV (tout en texte), renomme les colonnes, empile, corrige les types."""
    fichiers = lister_fichiers(dossier)
    if not fichiers:
        raise FileNotFoundError(f"Aucun fichier de session dans {dossier}")
    morceaux = []
    sessions_vues: dict[str, str] = {}
    for fichier in fichiers:
        # dtype=str : garde le zéro des codes département ("01") jusqu'au typage
        brut = pd.read_csv(fichier, sep=";", dtype=str, low_memory=False)
        manquantes = colonnes.colonnes_manquantes(brut)
        court = colonnes.renommer(brut)
        for session in court["session"].dropna().unique():
            if session in sessions_vues:
                raise ValueError(f"La session {session} est dans {sessions_vues[session]} "
                                 f"et {fichier.name} : gardez un seul fichier par session.")
            sessions_vues[session] = fichier.name
        print(f"{fichier.name} : {len(brut)} lignes, colonnes absentes : {manquantes}")
        morceaux.append(court)
    empile = pd.concat(morceaux, ignore_index=True, sort=False)
    typee, rapport = cleaning.fix_types(empile)
    print("Valeurs devenues NaN à la conversion :", {k: v for k, v in rapport.items() if v})
    return typee


if __name__ == "__main__":
    df = charger_sessions()
    print(df["session"].value_counts().sort_index())
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(SORTIE, index=False)
    print("Écrit :", SORTIE)
