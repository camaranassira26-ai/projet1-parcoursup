"""Dashboard Parcoursup : lancer avec  streamlit run app/dashboard.py"""
import sys
from pathlib import Path

import altair as alt
import streamlit as st

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from src import indicators as ind  # noqa: E402

FICHIER = RACINE / "data" / "processed" / "parcoursup.csv"
SOURCE = ("Parcoursup, ministere de l'Enseignement superieur, Licence Ouverte Etalab 2.0 "
          "- date de mise a jour : A COMPLETER")
PALETTE = "viridis"  # compatible daltonisme

st.set_page_config(page_title="Parcoursup : tension et profil des admis", layout="wide")


@st.cache_data
def charger():
    if FICHIER.exists():
        return ind.charger_donnees(FICHIER), False
    return ind.donnees_demo(), True


df_brut, est_demo = charger()

# --- Titre-question
st.title("Quelles filieres recoivent le plus de candidatures par place ?")
if est_demo:
    st.warning("DONNEES FICTIVES (demo) : placez le fichier nettoye dans "
               "data/processed/parcoursup.csv pour afficher les vraies donnees.")

# --- Filtres (appliques a toutes les vues)
with st.sidebar:
    st.header("Filtres")
    sessions = sorted(df_brut["session"].unique())
    periode = st.select_slider("Periode (sessions)", options=sessions,
                               value=(sessions[0], sessions[-1]))
    filieres = st.multiselect("Filiere", sorted(df_brut["filiere"].unique()),
                              default=sorted(df_brut["filiere"].unique()))
    regions = st.multiselect("Region", sorted(df_brut["region"].unique()),
                             default=sorted(df_brut["region"].unique()))
    seuil_places = st.number_input("Seuil minimal de places (petits effectifs)",
                                   min_value=1, value=10, step=1)
    seuil_tension = st.number_input("Seuil de 'formation tendue' (candidats par place)",
                                    min_value=1.0, value=5.0, step=0.5)

df = df_brut[df_brut["session"].between(*periode)
             & df_brut["filiere"].isin(filieres)
             & df_brut["region"].isin(regions)]
df = ind.ajouter_tension(df, seuil_places)

if df.empty:
    st.info("Aucune formation ne correspond aux filtres choisis.")
    st.stop()

# --- KPI
c1, c2, c3, c4 = st.columns(4)
c1.metric("Candidats par place (mediane)", f"{ind.tension_mediane(df):.1f}")
c2.metric(f"Formations tendues (> {seuil_tension:g} cand./place)",
          f"{ind.part_formations_tendues(df, seuil_tension):.0f} %")
ecart = ind.ecart_tension(df)
c3.metric("Ecart de tension entre 1re et derniere session",
          "n/a" if ecart != ecart else f"{ecart:+.1f}")
c4.metric("Taux d'acces (propositions / candidats)", f"{ind.taux_acces(df):.0f} %")
st.caption(f"{len(df):,} formations retenues (au moins {seuil_places} places).".replace(",", " "))

# --- Vue de comparaison : barres horizontales triees
par_filiere = ind.tension_par_filiere(df)
tete = par_filiere.iloc[0]
st.subheader(f"{tete['filiere']} est la filiere la plus tendue "
             f"({tete['tension_mediane']:.1f} candidats par place)")
max_tension = float(par_filiere["tension_mediane"].max())
barres = (alt.Chart(par_filiere).mark_bar()
          .encode(x=alt.X("tension_mediane:Q", title="Candidats par place (mediane)",
                          scale=alt.Scale(domain=[0, max_tension * 1.1])),
                  y=alt.Y("filiere:N", sort="-x", title="Filiere"),
                  color=alt.Color("tension_mediane:Q", scale=alt.Scale(scheme=PALETTE),
                                  legend=None),
                  tooltip=["filiere", alt.Tooltip("tension_mediane:Q", format=".1f")]))
st.altair_chart(barres, width="stretch")
st.caption(f"Source : {SOURCE}")

# --- Vue d'evolution : courbes
evo = ind.evolution_tension(df)
st.subheader("Evolution de la tension par filiere entre les sessions")
courbes = (alt.Chart(evo).mark_line(point=True)
           .encode(x=alt.X("session:O", title="Session"),
                   y=alt.Y("tension_mediane:Q", title="Candidats par place (mediane)"),
                   color=alt.Color("filiere:N", scale=alt.Scale(scheme=PALETTE), title="Filiere"),
                   shape=alt.Shape("filiere:N", title="Filiere"),
                   tooltip=["session", "filiere", alt.Tooltip("tension_mediane:Q", format=".1f")]))
st.altair_chart(courbes, width="stretch")
st.caption(f"Source : {SOURCE}")

# --- Limites (TB-05)
with st.expander("Limites des donnees et de l'analyse", expanded=True):
    st.markdown(
        "- Les colonnes Parcoursup changent entre sessions : elles ont ete harmonisees.\n"
        f"- Les formations de moins de {seuil_places} places sont exclues (ratios instables).\n"
        "- Certains indicateurs ne sont pas recalculables selon la note du producteur.\n"
        "- Une tension plus forte decrit une situation, elle n'en explique pas la cause."
    )

# --- Export (TB-08)
st.download_button("Exporter les donnees filtrees (CSV)",
                   df.to_csv(index=False).encode("utf-8"), "parcoursup_filtre.csv", "text/csv")
