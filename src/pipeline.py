"""Pipeline : fichiers bruts -> bronze -> silver -> gold -> exports.

    python src/pipeline.py
"""

import os
import time

import duckdb

RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DOSSIER_BRUT = os.path.join(RACINE, "data", "brut")
BASE = os.path.join(RACINE, "data", "ventes.duckdb")
SQL = os.path.join(RACINE, "sql")
RESULTATS = os.path.join(RACINE, "resultats")

ETAPES = ["01_bronze.sql", "02_silver.sql", "03_gold.sql"]


def executer_etape(con, fichier):
    with open(os.path.join(SQL, fichier), encoding="utf-8") as f:
        requete = f.read().replace("{DOSSIER_BRUT}", DOSSIER_BRUT.replace("\\", "/"))
    debut = time.time()
    con.execute(requete)
    print(f"  {fichier:<15} {time.time() - debut:5.1f} s")


def controles_qualite(con):
    """Arrête le pipeline si une règle n'est pas respectée."""
    regles = {
        "aucun doublon dans silver.ventes":
            "SELECT count(*) - count(DISTINCT id_ligne) FROM silver.ventes",
        "aucune quantité <= 0":
            "SELECT count(*) FROM silver.ventes WHERE quantite <= 0",
        "aucune vente sans magasin connu":
            "SELECT count(*) FROM gold.fait_ventes f LEFT JOIN gold.dim_magasin m USING (code_magasin) WHERE m.code_magasin IS NULL",
        "une ligne de fait par vente valide":
            "SELECT (SELECT count(*) FROM silver.ventes) - (SELECT count(*) FROM gold.fait_ventes)",
        "toutes les dates en 2025":
            "SELECT count(*) FROM silver.ventes WHERE year(date_vente) <> 2025",
        "bronze = silver + rejets + doublons":
            """SELECT (SELECT count(*) FROM bronze.ventes)
                    - (SELECT count(*) FROM silver.ventes)
                    - (SELECT count(*) FROM silver.ventes_rejetees)
                    - ((SELECT count(*) FROM bronze.ventes)
                       - (SELECT count(*) FROM (SELECT DISTINCT * EXCLUDE (charge_le) FROM bronze.ventes)))""",
    }
    for nom, requete in regles.items():
        erreurs = con.execute(requete).fetchone()[0]
        assert erreurs == 0, f"Contrôle échoué : {nom} ({erreurs})"
        print(f"  OK  {nom}")


def exporter(con):
    os.makedirs(RESULTATS, exist_ok=True)
    con.execute(f"COPY gold.kpi_mensuel TO '{RESULTATS}/kpi_mensuel.csv' (HEADER)")
    con.execute(f"COPY gold.kpi_promotions TO '{RESULTATS}/kpi_promotions.csv' (HEADER)")
    con.execute(f"""COPY (SELECT motif_rejet, count(*) AS nb_lignes FROM silver.ventes_rejetees
                          GROUP BY ALL ORDER BY 2 DESC)
                    TO '{RESULTATS}/rapport_rejets.csv' (HEADER)""")
    for table in ["fait_ventes", "dim_magasin", "dim_produit", "dim_date"]:
        con.execute(f"COPY gold.{table} TO '{RESULTATS}/{table}.parquet' (FORMAT parquet)")


def resume(con):
    bronze, silver, rejets = con.execute("""
        SELECT (SELECT count(*) FROM bronze.ventes),
               (SELECT count(*) FROM silver.ventes),
               (SELECT count(*) FROM silver.ventes_rejetees)""").fetchone()
    print(f"\n  Lignes reçues  : {bronze:>10_}".replace("_", " "))
    print(f"  Lignes valides : {silver:>10_}".replace("_", " "))
    print(f"  Lignes rejetées: {rejets:>10_}".replace("_", " "))
    print(f"  Doublons       : {bronze - silver - rejets:>10_}".replace("_", " "))


def lancer():
    if not os.path.exists(os.path.join(DOSSIER_BRUT, "ventes")):
        raise SystemExit("Données absentes : lancer d'abord  python src/generer_donnees.py")

    debut = time.time()
    with duckdb.connect(BASE) as con:
        print("Chargement")
        for etape in ETAPES:
            executer_etape(con, etape)
        print("Contrôles qualité")
        controles_qualite(con)
        exporter(con)
        resume(con)
    print(f"\nPipeline terminé en {time.time() - debut:.1f} s")


if __name__ == "__main__":
    lancer()
