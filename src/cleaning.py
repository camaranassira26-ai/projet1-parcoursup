"""Qualité des données et nettoyage (fichier du Membre 2).

Principe du cahier des charges (section 8) : on ne supprime rien sans trace écrite.
On ajoute donc des colonnes « flag_* » ; chaque exclusion de l'analyse est ensuite
justifiée dans docs/anomalies.md.

Les noms de colonnes ci-dessous sont les noms COURTS produits par src/loading.py :
à adapter dès que le dictionnaire de renommage du Membre 1 est figé.
"""
import pandas as pd

# --- Noms de colonnes (alignés avec RENOMMAGE dans src/colonnes.py)
CLE_FORMATION = ["session", "code_formation"]  # une formation = un code par session
COL_DEPARTEMENT = "code_departement"  # le code (01, 2A, 971), pas le nom du département
COLS_NUMERIQUES = ["capacite", "nb_candidats", "nb_candidats_pp", "nb_propositions",
                   "nb_admis", "taux_acces", "rang_dernier_appele_g1"]
COLS_POURCENTAGES = ["taux_acces", "pct_admis_femmes", "pct_admis_boursiers",
                     "pct_admis_bac_general", "pct_admis_bac_techno", "pct_admis_bac_pro",
                     "pct_admis_mention_tb", "pct_admis_mention_tbf"]
VALEURS_DEGUISEES = ["", "non renseigne", "nr", "n/a", "-"]


# ----------------------------------------------------------------- types (contrôle 3)
def fix_types(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Corrige les types et renvoie (df, rapport).

    - département en texte sur 2 caractères minimum : '1' -> '01', '2A' inchangé, '971' inchangé ;
    - colonnes numériques converties (virgule décimale acceptée) ;
    - le rapport compte les valeurs devenues NaN à la conversion (à journaliser).
    """
    df = df.copy()
    rapport = {}
    if COL_DEPARTEMENT in df.columns:
        dep = df[COL_DEPARTEMENT].astype("string").str.strip().str.replace(r"\.0$", "", regex=True)
        df[COL_DEPARTEMENT] = dep.str.upper().str.zfill(2)
    for col in COLS_NUMERIQUES + COLS_POURCENTAGES:
        if col not in df.columns:
            continue
        avant = df[col].notna().sum()
        texte = df[col].astype("string").str.replace(",", ".", regex=False).str.strip()
        df[col] = pd.to_numeric(texte, errors="coerce")
        rapport[col] = int(avant - df[col].notna().sum())
    if "session" in df.columns:
        df["session"] = pd.to_numeric(df["session"], errors="coerce").astype("Int64")
    return df, rapport


# ------------------------------------------------------- manquants (contrôle 2)
def compter_manquants_deguises(df: pd.DataFrame, colonnes: list[str]) -> pd.DataFrame:
    """Par colonne : NaN, zéros, -1 et chaînes « non renseigné » (valeurs déguisées)."""
    lignes = []
    for col in colonnes:
        s = df[col]
        texte = s.astype("string").str.strip().str.lower()
        nombres = pd.to_numeric(s, errors="coerce")
        lignes.append({
            "colonne": col,
            "nan": int(s.isna().sum()),
            "zero": int((nombres == 0).sum()),
            "moins_un": int((nombres == -1).sum()),
            "texte_vide_ou_nr": int(texte.isin(VALEURS_DEGUISEES).sum()),
        })
    return pd.DataFrame(lignes).set_index("colonne")


# ------------------------------------------------------------- doublons (contrôle 1)
def flag_duplicates(df: pd.DataFrame, cle: list[str] | None = None) -> pd.DataFrame:
    """Marque les doublons exacts et les doublons fonctionnels (même formation, même session).

    La première occurrence n'est jamais marquée : seules les copies le sont.
    """
    cle = [c for c in (cle or CLE_FORMATION) if c in df.columns]
    df = df.copy()
    df["flag_doublon_exact"] = df.duplicated(keep="first")
    df["flag_doublon_fonctionnel"] = df.duplicated(subset=cle, keep="first") if cle else False
    return df


# ------------------------------------------------- petites formations (décision d'équipe)
def flag_small_formations(df: pd.DataFrame, seuil: int = 10) -> pd.DataFrame:
    """Marque les formations de moins de `seuil` places : leurs ratios sont instables."""
    df = df.copy()
    df["flag_petite_formation"] = df["capacite"] < seuil
    return df


# ----------------------------------------------------------- aberrations (contrôle 4)
def bornes_iqr(serie: pd.Series, k: float = 1.5) -> tuple[float, float]:
    """Bornes de l'écart interquartile : [Q1 - k*IQR, Q3 + k*IQR]."""
    q1, q3 = serie.quantile([0.25, 0.75])
    return float(q1 - k * (q3 - q1)), float(q3 + k * (q3 - q1))


def flag_aberrantes(df: pd.DataFrame, col_iqr: str = "ratio_candidats_place") -> pd.DataFrame:
    """Marque : capacité invalide, admis > capacité, pourcentages hors [0, 100], IQR.

    L'IQR sert à SIGNALER, pas à supprimer : une formation très demandée est réelle.
    """
    df = df.copy()
    df["flag_capacite_invalide"] = df["capacite"].isna() | (df["capacite"] <= 0)
    if "nb_admis" in df.columns:
        df["flag_admis_sup_capacite"] = df["nb_admis"] > df["capacite"]
    pct = [c for c in COLS_POURCENTAGES if c in df.columns]
    df["flag_pct_hors_domaine"] = ((df[pct] < 0) | (df[pct] > 100)).any(axis=1)
    if col_iqr not in df.columns:
        valide = df["capacite"].where(df["capacite"] > 0)
        df[col_iqr] = df["nb_candidats"] / valide
    bas, haut = bornes_iqr(df[col_iqr].dropna())
    df["flag_aberrant_iqr"] = (df[col_iqr] < bas) | (df[col_iqr] > haut)
    return df


# ------------------------------------------------ ruptures et couverture (contrôles 5, 6)
def rupture_colonnes(df: pd.DataFrame) -> pd.DataFrame:
    """% de valeurs renseignées par colonne et par session : un 0 % signale une rupture."""
    return (df.drop(columns=[c for c in df.columns if c.startswith("flag_")])
            .groupby("session").agg(lambda s: s.notna().mean() * 100).T.round(1))


def couverture(df: pd.DataFrame) -> pd.DataFrame:
    """Lignes, départements et régions distincts par session (sessions partielles ?)."""
    agg = {"lignes": ("session", "size")}
    if COL_DEPARTEMENT in df.columns:
        agg["departements"] = (COL_DEPARTEMENT, "nunique")
    if "region" in df.columns:
        agg["regions"] = ("region", "nunique")
    return df.groupby("session").agg(**agg)


# ---------------------------------------------------------------------- synthèse
def nettoyer(df: pd.DataFrame, seuil_petites: int = 10) -> tuple[pd.DataFrame, dict]:
    """Enchaîne types et flags. Ne supprime aucune ligne. Renvoie (df, rapport_types)."""
    df, rapport = fix_types(df)
    df = flag_duplicates(df)
    df = flag_small_formations(df, seuil_petites)
    df = flag_aberrantes(df)
    return df, rapport


def masque_analyse(df: pd.DataFrame) -> pd.Series:
    """Lignes gardées pour l'analyse : ni copie exacte, ni capacité invalide."""
    return ~(df["flag_doublon_exact"] | df["flag_capacite_invalide"])


def rapport_flags(df: pd.DataFrame) -> pd.DataFrame:
    """Nombre et part de lignes par flag : de quoi remplir le champ « Ampleur » des anomalies."""
    flags = [c for c in df.columns if c.startswith("flag_")]
    n = df[flags].fillna(False).astype(bool).sum()
    return pd.DataFrame({"n_lignes": n, "pct": (n / len(df) * 100).round(2)})


def avant_apres(df_avant: pd.DataFrame, df_nettoye: pd.DataFrame) -> pd.DataFrame:
    """Tableau récapitulatif avant / après nettoyage pour le notebook (section 3)."""
    garde = masque_analyse(df_nettoye)
    return pd.DataFrame({
        "avant": {"lignes": len(df_avant),
                  "colonnes": df_avant.shape[1],
                  "manquants_capacite": int(
                      pd.to_numeric(df_avant["capacite"], errors="coerce").isna().sum())},
        "apres": {"lignes": int(garde.sum()),
                  "colonnes": df_nettoye.shape[1],
                  "manquants_capacite": int(df_nettoye.loc[garde, "capacite"].isna().sum())},
    })
