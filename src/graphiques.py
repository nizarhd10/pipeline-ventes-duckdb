"""Crée les graphiques à partir de la couche gold.

    python src/graphiques.py
"""

import os

import duckdb
import matplotlib.pyplot as plt

RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BASE = os.path.join(RACINE, "data", "ventes.duckdb")
SORTIE = os.path.join(RACINE, "resultats")

BLEU, GRIS = "#2563eb", "#94a3b8"


def style(ax, titre):
    ax.set_title(titre, loc="left", fontsize=12, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)


def ca_mensuel(con):
    df = con.sql("""
        SELECT mois, nom_mois, sum(chiffre_affaires) / 1e6 AS ca
        FROM gold.kpi_mensuel GROUP BY ALL ORDER BY mois""").df()
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(df["nom_mois"].str[:3], df["ca"], color=BLEU)
    ax.set_ylabel("Millions d'euros")
    style(ax, "Chiffre d'affaires mensuel 2025")
    fig.tight_layout()
    fig.savefig(os.path.join(SORTIE, "ca_mensuel.png"), dpi=120)


def effet_promotions(con):
    df = con.sql("""
        SELECT remise_pct,
               avg(hausse_volume) * 100 AS hausse,
               avg(part_remise_dans_ca) * 100 AS cout
        FROM gold.kpi_promotions GROUP BY ALL ORDER BY remise_pct""").df()
    fig, ax = plt.subplots(figsize=(9, 4))
    x = range(len(df))
    ax.bar([i - 0.2 for i in x], df["hausse"], width=0.4, color=BLEU, label="Hausse des volumes vendus")
    ax.bar([i + 0.2 for i in x], df["cout"], width=0.4, color=GRIS, label="Coût de la remise (% du CA)")
    ax.set_xticks(list(x), [f"-{r} %" for r in df["remise_pct"]])
    ax.set_xlabel("Remise accordée")
    ax.set_ylabel("%")
    ax.legend(frameon=False)
    style(ax, "Efficacité des promotions selon la remise")
    fig.tight_layout()
    fig.savefig(os.path.join(SORTIE, "effet_promotions.png"), dpi=120)


if __name__ == "__main__":
    with duckdb.connect(BASE, read_only=True) as con:
        ca_mensuel(con)
        effet_promotions(con)
    print("Graphiques enregistrés dans resultats/")
