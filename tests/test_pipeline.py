"""Tests de la couche silver sur un petit jeu de données.

    pytest
"""

import os

import duckdb
import pytest

SQL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sql")

VENTES = """id_ligne,id_ticket,date_vente,code_magasin,code_produit,quantite,prix_unitaire
1,T1,2025-03-01,M001,P0001,2,1.50
1,T1,2025-03-01,M001,P0001,2,1.50
2,T2,02/03/2025,M001,P0001,1,1.50
3,T3,2025-03-03,M001,P0001,-1,1.50
4,T4,2025-03-04,M999,P0001,1,1.50
5,T5,2025-03-05,M001,P9999,1,1.50
6,T6,2025-03-06,M001,P0001,1,
"""


@pytest.fixture
def con(tmp_path):
    (tmp_path / "ventes").mkdir()
    (tmp_path / "ventes" / "ventes_2025_03.csv").write_text(VENTES, encoding="utf-8")
    (tmp_path / "magasins.csv").write_text("code_magasin,nom,ville,region,format\nM001,Test,Toulouse,Occitanie,Proximité\n", encoding="utf-8")
    (tmp_path / "produits.csv").write_text("code_produit,libelle,categorie,marque,prix_catalogue\nP0001,Eau,Boissons,Premier prix,1.50\n", encoding="utf-8")
    (tmp_path / "promotions.csv").write_text("code_promo,code_produit,date_debut,date_fin,remise_pct,mecanique\n", encoding="utf-8")

    c = duckdb.connect()
    for fichier in ["01_bronze.sql", "02_silver.sql"]:
        with open(os.path.join(SQL, fichier), encoding="utf-8") as f:
            c.execute(f.read().replace("{DOSSIER_BRUT}", str(tmp_path).replace("\\", "/")))
    return c


def test_doublons_supprimes(con):
    assert con.execute("SELECT count(*) FROM silver.ventes WHERE id_ligne = 1").fetchone()[0] == 1


def test_deux_formats_de_date(con):
    dates = [str(d[0]) for d in con.execute("SELECT date_vente FROM silver.ventes ORDER BY 1").fetchall()]
    assert dates == ["2025-03-01", "2025-03-02"]


def test_motifs_de_rejet(con):
    motifs = dict(con.execute("SELECT id_ligne, motif_rejet FROM silver.ventes_rejetees").fetchall())
    assert motifs == {
        3: "Quantité invalide",
        4: "Magasin inconnu",
        5: "Produit inconnu",
        6: "Prix manquant",
    }
