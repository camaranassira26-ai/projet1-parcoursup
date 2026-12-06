"""Calcul des indicateurs et des tests statistiques du projet Parcoursup.

Toutes les fonctions attendent la table empilée produite par src/loading.py,
avec les noms de colonnes courts définis par l'équipe (voir COLONNES).
Elles sont appelées à la fois par le notebook et par le tableau de bord.
"""

import numpy as np
import pandas as pd
from scipy import stats

# Noms courts attendus. Si Membre 1 choisit d'autres noms, on ne change que ce dictionnaire.
COLONNES = {
    "session": "session",
    "statut": "statut",  # public / privé
    "region": "region",
    "filiere": "filiere_agregee",
    "capacite": "capacite",
    "candidats": "nb_candidats",
    "propositions": "nb_propositions",
    "admis": "nb_admis",
    "taux_acces": "taux_acces",
    "boursiers": "pct_admis_boursiers",
    "femmes": "pct_admis_femmes",
}
C = COLONNES


# ---------------------------------------------------------------------------
# 1. Indicateurs par formation (une valeur par ligne)
# ---------------------------------------------------------------------------

def _division_sure(numerateur: pd.Series, denominateur: pd.Series) -> pd.Series:
    """Divise en renvoyant NaN quand le dénominateur vaut 0 ou manque.

    Une capacité nulle donnerait une valeur infinie qui fausserait médianes et graphiques.
    """
    denominateur = denominateur.where(denominateur > 0)
    return numerateur / denominateur


def ratio_candidats_place(df: pd.DataFrame) -> pd.Series:
    """Nombre de candidats pour une place (indicateur principal de tension)."""
    return _division_sure(df[C["candidats"]], df[C["capacite"]])


def taux_proposition(df: pd.DataFrame) -> pd.Series:
    """Part des candidats ayant reçu une proposition d'admission, en %.

    Contrairement au taux d'accès officiel, cet indicateur se recalcule à partir des données.
    """
    return 100 * _division_sure(df[C["propositions"]], df[C["candidats"]])


def ajouter_indicateurs(df: pd.DataFrame) -> pd.DataFrame:
    """Renvoie une copie de la table avec les colonnes d'indicateurs ajoutées."""
    out = df.copy()
    out["ratio_candidats_place"] = ratio_candidats_place(out)
    out["taux_proposition"] = taux_proposition(out)
    return out


# ---------------------------------------------------------------------------
# 2. Indicateurs agrégés (par filière, région, session...)
# ---------------------------------------------------------------------------

def ratio_agrege(df: pd.DataFrame, par: list[str] | str) -> pd.DataFrame:
    """Ratio candidats / place d'un groupe = somme des candidats / somme des places.

    On ne fait PAS la moyenne des ratios : une formation de 10 places pèserait
    autant qu'une licence de 1 000 places.
    """
    par = [par] if isinstance(par, str) else par
    g = df.groupby(par, observed=True).agg(
        nb_formations=(C["capacite"], "size"),
        capacite=(C["capacite"], "sum"),
        candidats=(C["candidats"], "sum"),
        ratio_median_formations=("ratio_candidats_place", "median"),
    )
    g["ratio_agrege"] = _division_sure(g["candidats"], g["capacite"])
    return g.reset_index().sort_values("ratio_agrege", ascending=False)


def croisement(df: pd.DataFrame, lignes: str, colonnes: str,
               valeur: str = "ratio_candidats_place", fonction: str = "median") -> pd.DataFrame:
    """Tableau croisé, ex. filière x session (exigence EF-04)."""
    return df.pivot_table(index=lignes, columns=colonnes, values=valeur,
                          aggfunc=fonction, observed=True)


# ---------------------------------------------------------------------------
# 3. Description d'une distribution (EF-03)
# ---------------------------------------------------------------------------

def decrire(serie: pd.Series) -> pd.Series:
    """Tendance centrale, dispersion et asymétrie d'une variable quantitative."""
    s = serie.dropna()
    q1, q3 = s.quantile([0.25, 0.75])
    return pd.Series({
        "n": len(s),
        "moyenne": s.mean(),
        "mediane": s.median(),
        "ecart_type": s.std(),
        "q1": q1,
        "q3": q3,
        "iqr": q3 - q1,
        "min": s.min(),
        "max": s.max(),
        "asymetrie": s.skew(),  # > 1 : forte asymétrie à droite, on préfère la médiane
    })


def bornes_iqr(serie: pd.Series, k: float = 1.5) -> tuple[float, float]:
    """Bornes de la règle de l'écart interquartile pour repérer les valeurs extrêmes."""
    q1, q3 = serie.quantile([0.25, 0.75])
    return q1 - k * (q3 - q1), q3 + k * (q3 - q1)


# ---------------------------------------------------------------------------
# 4. Tests d'hypothèses (EF-05)
# ---------------------------------------------------------------------------

def test_mann_whitney(df: pd.DataFrame, groupe: str, valeur: str,
                      modalite_a: str, modalite_b: str) -> dict:
    """Compare les valeurs de deux groupes (ex. public / privé) sans supposer la normalité.

    H0 : les deux groupes ont la même distribution.
    """
    a = df.loc[df[groupe] == modalite_a, valeur].dropna()
    b = df.loc[df[groupe] == modalite_b, valeur].dropna()
    res = stats.mannwhitneyu(a, b, alternative="two-sided")
    return {
        "test": "Mann-Whitney",
        f"n_{modalite_a}": len(a), f"n_{modalite_b}": len(b),
        f"mediane_{modalite_a}": a.median(), f"mediane_{modalite_b}": b.median(),
        "statistique": res.statistic,
        "p_value": res.pvalue,
        "significatif_5pct": res.pvalue < 0.05,
    }


def test_spearman(df: pd.DataFrame, x: str, y: str) -> dict:
    """Mesure si x et y varient dans le même sens (corrélation de rang, robuste aux extrêmes).

    rho proche de +1 : ensemble ; proche de -1 : en sens inverse ;
    proche de 0 : pas de lien monotone.
    """
    d = df[[x, y]].dropna()
    res = stats.spearmanr(d[x], d[y])
    return {
        "test": "Spearman",
        "n": len(d),
        "rho": res.statistic,
        "p_value": res.pvalue,
        "significatif_5pct": res.pvalue < 0.05,
    }


def spearman_par_groupe(df: pd.DataFrame, x: str, y: str, groupe: str,
                        n_min: int = 30) -> pd.DataFrame:
    """Refait la corrélation dans chaque groupe (ex. filière).

    Sert à discuter un facteur de confusion (EF-08).
    """
    lignes = []
    for nom, sous_df in df.groupby(groupe, observed=True):
        d = sous_df[[x, y]].dropna()
        if len(d) >= n_min:
            r = stats.spearmanr(d[x], d[y])
            lignes.append({groupe: nom, "n": len(d), "rho": r.statistic, "p_value": r.pvalue})
    return pd.DataFrame(lignes).sort_values("rho")


if __name__ == "__main__":
    # Petit essai sur des données inventées, pour vérifier que tout tourne.
    rng = np.random.default_rng(0)
    n = 500
    demo = pd.DataFrame({
        "session": rng.choice([2023, 2024, 2025], n),
        "statut": rng.choice(["Public", "Privé"], n),
        "filiere_agregee": rng.choice(["Licence", "BTS", "CPGE", "BUT"], n),
        "capacite": rng.integers(0, 300, n),
        "nb_candidats": rng.integers(10, 5000, n),
        "nb_propositions": rng.integers(5, 800, n),
        "taux_acces": rng.uniform(5, 100, n),
        "pct_admis_boursiers": rng.uniform(0, 60, n),
    })
    demo = ajouter_indicateurs(demo)
    print(decrire(demo["ratio_candidats_place"]).round(2))
    print(ratio_agrege(demo, "filiere_agregee"))
    print(test_mann_whitney(demo, "statut", "taux_acces", "Public", "Privé"))
    print(test_spearman(demo, "taux_acces", "pct_admis_boursiers"))
