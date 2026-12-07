"""Tableau de bord Parcoursup : où se trouve la vraie sélectivité ?

Lancement depuis la racine du dépôt :  streamlit run app/dashboard.py
Les calculs viennent de src/ (mêmes fonctions que le notebook) : rien n'est recalculé à la main ici.
"""

import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

RACINE = Path(__file__).resolve().parents[1]
sys.path.append(str(RACINE))

from src import indicators as ind  # noqa: E402 (import après sys.path)
from src.colonnes import renommer  # noqa: E402

FICHIER_PARQUET = RACINE / "data" / "processed" / "parcoursup.parquet"
DOSSIER_BRUT = RACINE / "data" / "raw"
SOURCE = "Source : Parcoursup, MESR (SIES), Licence Ouverte Etalab 2.0"
COULEUR = "#21918c"  # couleur de la palette viridis, lisible par les daltoniens
SEUIL_PETITES = 10  # capacité en dessous de laquelle les taux deviennent instables
N_MIN_COMPARAISON = 30  # nombre minimal de formations par statut pour comparer public / privé

st.set_page_config(page_title="Parcoursup : la vraie sélectivité", layout="wide")


# ---------------------------------------------------------------------------
# Données
# ---------------------------------------------------------------------------

@st.cache_data
def charger_donnees() -> pd.DataFrame:
    """Charge la table empilée si elle existe, sinon la session brute disponible."""
    if FICHIER_PARQUET.exists():
        df = pd.read_parquet(FICHIER_PARQUET)
    else:
        # En attendant la table empilée de src/loading.py : on empile les CSV de data/raw/
        fichiers = sorted(DOSSIER_BRUT.glob("fr-esr-parcoursup*.csv"))
        if not fichiers:
            return pd.DataFrame()
        df = pd.concat([renommer(pd.read_csv(f, sep=";")) for f in fichiers], ignore_index=True)
    # La table peut déjà avoir les noms courts (Parquet) ou les noms officiels (CSV brut)
    if "capacite" not in df.columns:
        df = renommer(df)
    if "statut_simplifie" not in df.columns and "statut" in df.columns:
        est_public = df["statut"].str.lower().str.startswith("public")
        df["statut_simplifie"] = est_public.map({True: "Public", False: "Privé"})
    # Après empilement, l'index peut contenir des doublons : on le remet à plat
    df = df.reset_index(drop=True)
    df["session"] = pd.to_numeric(df["session"], errors="coerce").astype("Int64")
    return ind.ajouter_indicateurs(df)


def source(texte_sup: str = "") -> None:
    st.caption(f"{SOURCE}{' — ' + texte_sup if texte_sup else ''}")


df_complet = charger_donnees()
if df_complet.empty:
    st.error("Aucune donnée trouvée. Lancez d'abord `python src/download.py` (voir README).")
    st.stop()


# ---------------------------------------------------------------------------
# Filtres (barre latérale) : ils s'appliquent à toutes les vues (TB-02)
# ---------------------------------------------------------------------------

st.sidebar.header("Filtres")
sessions = sorted(df_complet["session"].dropna().unique())
choix_sessions = st.sidebar.multiselect("Session", sessions, default=sessions)
filieres = sorted(df_complet["filiere_agregee"].dropna().unique())
choix_filieres = st.sidebar.multiselect("Filière (vide = toutes)", filieres)
regions = sorted(df_complet["region"].dropna().unique())
choix_regions = st.sidebar.multiselect("Région (vide = toutes)", regions)
choix_statut = st.sidebar.radio("Statut", ["Tous", "Public", "Privé"], horizontal=True)
exclure_petites = st.sidebar.checkbox(
    f"Exclure les formations de moins de {SEUIL_PETITES} places", value=True,
    help="Leurs taux (0 %, 50 %, 100 %...) varient fortement avec un ou deux candidats.",
)

df = df_complet[df_complet["session"].isin(choix_sessions)]
if choix_filieres:
    df = df[df["filiere_agregee"].isin(choix_filieres)]
if choix_regions:
    df = df[df["region"].isin(choix_regions)]
if choix_statut != "Tous":
    df = df[df["statut_simplifie"] == choix_statut]
if exclure_petites:
    df = df[df["capacite"] >= SEUIL_PETITES]

if df.empty:
    st.warning("Aucune formation ne correspond à ces filtres.")
    st.stop()


# ---------------------------------------------------------------------------
# En-tête : réponse à la question principale (TB-01)
# ---------------------------------------------------------------------------

par_filiere = ind.ratio_agrege(df, "filiere_agregee")
top = par_filiere.iloc[0]

st.title("Parcoursup : où se trouve la vraie sélectivité ?")
st.markdown(
    f"**{top['filiere_agregee']}** est la filière la plus demandée de la sélection, avec "
    f"**{top['ratio_agrege']:.0f} candidats par place**. Une formation typique en reçoit "
    f"**{df['ratio_candidats_place'].median():.0f}**."
)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Formations", f"{len(df):,}".replace(",", " "))
k2.metric("Candidats par place (médiane)", f"{df['ratio_candidats_place'].median():.1f}")
k3.metric("Taux d'accès médian", f"{df['taux_acces'].median():.0f} %",
          help="Fourni par le ministère, non recalculable à partir des données.")
k4.metric("Boursiers parmi les admis (médiane)", f"{df['pct_admis_boursiers'].median():.0f} %")
st.info("Un lycéen peut formuler jusqu'à 10 vœux : il est compté dans plusieurs formations. "
        "Le nombre de candidats par place mesure donc la demande, pas une concurrence réelle.")


# ---------------------------------------------------------------------------
# Vues
# ---------------------------------------------------------------------------

onglet_filieres, onglet_evolution, onglet_statut, onglet_detail, onglet_limites = st.tabs(
    ["Comparer les filières", "Évolution", "Public / privé", "Détail par formation",
     "Limites des données"]
)

with onglet_filieres:
    st.subheader(f"{top['filiere_agregee']} est la filière la plus tendue : "
                 f"{top['ratio_agrege']:.0f} candidats par place")
    graphique = alt.Chart(par_filiere).mark_bar(color=COULEUR).encode(
        x=alt.X("ratio_agrege:Q", title="Candidats par place (total candidats / total places)",
                scale=alt.Scale(zero=True)),
        y=alt.Y("filiere_agregee:N", sort="-x", title=None),
        tooltip=[alt.Tooltip("filiere_agregee:N", title="Filière"),
                 alt.Tooltip("ratio_agrege:Q", title="Candidats par place", format=".1f"),
                 alt.Tooltip("ratio_median_formations:Q", title="Médiane par formation",
                             format=".1f"),
                 alt.Tooltip("nb_formations:Q", title="Formations")],
    ).properties(height=380)
    st.altair_chart(graphique, width="stretch")
    source("survolez une barre pour voir la médiane par formation")

with onglet_evolution:
    if df["session"].nunique() < 2:
        st.info("Une seule session est disponible pour l'instant : l'évolution s'affichera "
                "quand plusieurs sessions seront chargées.")
    else:
        evo = ind.ratio_agrege(df, ["session", "filiere_agregee"])
        global_evo = ind.ratio_agrege(df, "session").sort_values("session")
        premiere, derniere = global_evo.iloc[0], global_evo.iloc[-1]
        variation = derniere["ratio_agrege"] / premiere["ratio_agrege"] - 1
        if abs(variation) < 0.02:
            sens = "reste stable"
        else:
            sens = "augmente" if variation > 0 else "diminue"
        st.subheader(f"La demande {sens} : de {premiere['ratio_agrege']:.1f} à "
                     f"{derniere['ratio_agrege']:.1f} candidats par place entre "
                     f"{int(premiere['session'])} et {int(derniere['session'])}")

        # Trop de filières pour une couleur chacune : on en met quelques-unes en avant,
        # les autres restent en gris pour le contexte.
        derniere_session = evo["session"].max()
        classement = (evo[evo["session"] == derniere_session]
                      .sort_values("ratio_agrege", ascending=False)["filiere_agregee"].tolist())
        en_avant = st.multiselect("Filières mises en avant (5 maximum)", classement,
                                  default=classement[:5], max_selections=5)
        evo["groupe"] = evo["filiere_agregee"].where(
            evo["filiere_agregee"].isin(en_avant), "Autres filières")

        axe_x = alt.X("session:O", title="Session", axis=alt.Axis(labelAngle=0))
        axe_y = alt.Y("ratio_agrege:Q", title="Candidats par place", scale=alt.Scale(zero=True))
        infobulle = [alt.Tooltip("filiere_agregee:N", title="Filière"),
                     alt.Tooltip("session:O", title="Session"),
                     alt.Tooltip("ratio_agrege:Q", title="Candidats par place", format=".1f")]

        fond = alt.Chart(evo[evo["groupe"] == "Autres filières"]).mark_line(
            color="#9e9e9e", opacity=0.5, strokeWidth=1.5, point=False
        ).encode(x=axe_x, y=axe_y, detail="filiere_agregee:N", tooltip=infobulle)

        # Palette Okabe-Ito : couleurs distinctes, conçues pour les daltoniens
        palette = ["#E69F00", "#56B4E9", "#009E73", "#F0E442", "#CC79A7"]
        couleur = alt.Color("filiere_agregee:N", title="Filière",
                            scale=alt.Scale(domain=en_avant, range=palette[:len(en_avant)]),
                            legend=None)
        mis_en_avant = evo[evo["groupe"] != "Autres filières"]
        lignes = alt.Chart(mis_en_avant).mark_line(strokeWidth=3, point=alt.OverlayMarkDef(size=70)
                                                   ).encode(x=axe_x, y=axe_y, color=couleur,
                                                            tooltip=infobulle)
        # Nom écrit au bout de chaque courbe : l'information ne repose pas sur la couleur seule
        etiquettes = alt.Chart(mis_en_avant[mis_en_avant["session"] == derniere_session]).mark_text(
            align="left", dx=10, fontSize=13, fontWeight="bold"
        ).encode(x=axe_x, y=axe_y, text="filiere_agregee:N", color=couleur)

        # Marge à droite pour que les noms des filières ne soient pas coupés
        st.altair_chart((fond + lignes + etiquettes).properties(
            height=420, padding={"left": 5, "top": 5, "bottom": 5, "right": 150}),
                        width="stretch")
        st.caption("En gris : les autres filières. Survolez une courbe pour voir son nom et "
                   "sa valeur.")
        source("attention aux changements de nomenclature entre sessions")

with onglet_statut:
    effectifs = pd.crosstab(df["filiere_agregee"], df["statut_simplifie"])
    comparables = [
        f for f in effectifs.index
        if all(effectifs.loc[f].get(s, 0) >= N_MIN_COMPARAISON for s in ["Public", "Privé"])
    ]
    if not comparables:
        st.info(f"Aucune filière de la sélection ne compte au moins {N_MIN_COMPARAISON} formations "
                "publiques et privées : comparaison impossible.")
    else:
        comp = (df[df["filiere_agregee"].isin(comparables)]
                .groupby(["filiere_agregee", "statut_simplifie"], observed=True)["taux_acces"]
                .median().reset_index())
        large = comp.pivot(index="filiere_agregee", columns="statut_simplifie", values="taux_acces")
        nb_prive_plus = int((large["Privé"] > large["Public"]).sum())
        st.subheader(f"Le privé est plus accessible que le public dans {nb_prive_plus} filière(s) "
                     f"comparable(s) sur {len(large)}")
        graphique = alt.Chart(comp).mark_bar().encode(
            x=alt.X("taux_acces:Q", title="Taux d'accès médian (%)",
                    scale=alt.Scale(domain=[0, 100])),
            y=alt.Y("statut_simplifie:N", title=None),
            row=alt.Row("filiere_agregee:N", title=None,
                        header=alt.Header(labelAngle=0, labelAlign="left")),
            color=alt.Color("statut_simplifie:N", title="Statut",
                            scale=alt.Scale(scheme="viridis")),
            tooltip=["filiere_agregee", "statut_simplifie",
                     alt.Tooltip("taux_acces:Q", format=".0f")],
        ).properties(height=40)
        st.altair_chart(graphique, width="stretch")
        source(f"filières comptant au moins {N_MIN_COMPARAISON} formations de chaque statut")

with onglet_detail:
    recherche = st.text_input("Rechercher un établissement, une commune ou une formation")
    colonnes = [c for c in ["session", "etablissement", "commune", "region", "filiere_agregee",
                            "filiere_detaillee", "statut_simplifie", "capacite", "nb_candidats",
                            "ratio_candidats_place", "taux_acces", "pct_admis_boursiers"]
                if c in df.columns]
    detail = df[colonnes]
    if recherche:
        texte = detail.astype(str).apply(
            lambda col: col.str.contains(recherche, case=False, regex=False)
        )
        detail = detail[texte.any(axis=1)]
    st.dataframe(detail.sort_values("ratio_candidats_place", ascending=False),
                 width="stretch", hide_index=True)
    st.download_button("Exporter ces données en CSV (TB-08)",
                       detail.to_csv(index=False, sep=";").encode("utf-8-sig"),
                       file_name="parcoursup_selection.csv", mime="text/csv")
    source()

with onglet_limites:
    st.markdown(f"""
- **Vœux multiples** : un lycéen formule jusqu'à 10 vœux et compte dans plusieurs formations ;
  le nombre de candidats par place mesure la demande, pas la concurrence réelle.
- **Taux d'accès** : fourni par le ministère, il ne peut pas être recalculé à partir de ces données.
- **Petites formations** : sous {SEUIL_PETITES} places, les taux deviennent extrêmes ;
  elles sont exclues par défaut.
- **Comparaisons public / privé** : limitées aux filières comptant au moins
  {N_MIN_COMPARAISON} formations de chaque statut, car public et privé ne proposent
  pas les mêmes filières.
- **Corrélation n'est pas causalité** : un écart entre groupes ne dit pas ce qui le provoque.
- **Couverture** : formations hors apprentissage ; certains établissements recrutent
  hors Parcoursup.
""")
    source()
