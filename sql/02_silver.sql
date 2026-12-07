-- Silver : données typées, nettoyées et contrôlées

CREATE SCHEMA IF NOT EXISTS silver;

CREATE OR REPLACE TABLE silver.magasins AS
SELECT code_magasin, nom, ville, region, format FROM bronze.magasins;

CREATE OR REPLACE TABLE silver.produits AS
SELECT code_produit, libelle, categorie, marque, CAST(prix_catalogue AS DECIMAL(10, 2)) AS prix_catalogue
FROM bronze.produits;

CREATE OR REPLACE TABLE silver.promotions AS
SELECT code_promo, code_produit,
       CAST(date_debut AS DATE) AS date_debut,
       CAST(date_fin AS DATE) AS date_fin,
       CAST(remise_pct AS INTEGER) AS remise_pct,
       mecanique
FROM bronze.promotions;

-- Typage, deux formats de date acceptés, doublons supprimés
CREATE OR REPLACE TEMP TABLE ventes_typees AS
SELECT DISTINCT
    CAST(id_ligne AS BIGINT) AS id_ligne,
    id_ticket,
    COALESCE(TRY_STRPTIME(date_vente, '%Y-%m-%d'), TRY_STRPTIME(date_vente, '%d/%m/%Y'))::DATE AS date_vente,
    code_magasin,
    code_produit,
    TRY_CAST(quantite AS INTEGER) AS quantite,
    TRY_CAST(prix_unitaire AS DECIMAL(10, 2)) AS prix_unitaire,
    regexp_extract(filename, '[^/\\]+$') AS fichier_source
FROM bronze.ventes;

CREATE OR REPLACE TEMP TABLE ventes_controlees AS
SELECT v.*,
    CASE
        WHEN v.date_vente IS NULL                  THEN 'Date illisible'
        WHEN v.quantite IS NULL OR v.quantite <= 0 THEN 'Quantité invalide'
        WHEN v.prix_unitaire IS NULL               THEN 'Prix manquant'
        WHEN m.code_magasin IS NULL                THEN 'Magasin inconnu'
        WHEN p.code_produit IS NULL                THEN 'Produit inconnu'
    END AS motif_rejet
FROM ventes_typees v
LEFT JOIN silver.magasins m USING (code_magasin)
LEFT JOIN silver.produits p USING (code_produit);

CREATE OR REPLACE TABLE silver.ventes AS
SELECT * EXCLUDE (motif_rejet) FROM ventes_controlees WHERE motif_rejet IS NULL;

CREATE OR REPLACE TABLE silver.ventes_rejetees AS
SELECT * FROM ventes_controlees WHERE motif_rejet IS NOT NULL;
