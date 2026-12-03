"""Télécharge les tables Parcoursup dans data/raw/ et trace la date de téléchargement.

Usage : python src/download.py

À COMPLÉTER : renseignez dans SOURCES l'URL de chaque session (bouton « Télécharger »
de la page du jeu de données sur data.gouv.fr, « Parcoursup : vœux de poursuite d'études
et réponses des établissements »). Ne rien mettre d'autre que des URLs publiques.
"""
import csv
import urllib.request
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
DOSSIER_RAW = RACINE / "data" / "raw"
JOURNAL = DOSSIER_RAW / "telechargements.csv"

# session -> URL du fichier CSV (à compléter)
SOURCES: dict[int, str] = {
    # 2023: "https://...",
    # 2024: "https://...",
    # 2025: "https://...",
}


def telecharger(session: int, url: str) -> Path:
    """Télécharge une session et renvoie le chemin du fichier local."""
    DOSSIER_RAW.mkdir(parents=True, exist_ok=True)
    cible = DOSSIER_RAW / f"parcoursup_{session}.csv"
    urllib.request.urlretrieve(url, cible)
    return cible


def tracer(session: int, url: str) -> None:
    """Ajoute une ligne (session, URL, date) au journal des téléchargements."""
    nouveau = not JOURNAL.exists()
    with JOURNAL.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if nouveau:
            writer.writerow(["session", "url", "date_telechargement"])
        writer.writerow([session, url, date.today().isoformat()])


def main() -> None:
    if not SOURCES:
        print("SOURCES est vide : complétez les URLs dans src/download.py.")
        return
    for session, url in SOURCES.items():
        chemin = telecharger(session, url)
        tracer(session, url)
        print(f"Session {session} -> {chemin}")


if __name__ == "__main__":
    main()
