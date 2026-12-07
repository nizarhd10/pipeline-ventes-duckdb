-- Bronze : fichiers bruts chargés tels quels

CREATE SCHEMA IF NOT EXISTS bronze;

CREATE OR REPLACE TABLE bronze.ventes AS
SELECT *, now() AS charge_le
FROM read_csv('{DOSSIER_BRUT}/ventes/ventes_2025_*.csv', all_varchar = true, filename = true);

CREATE OR REPLACE TABLE bronze.magasins AS
SELECT * FROM read_csv('{DOSSIER_BRUT}/magasins.csv', all_varchar = true);

CREATE OR REPLACE TABLE bronze.produits AS
SELECT * FROM read_csv('{DOSSIER_BRUT}/produits.csv', all_varchar = true);

CREATE OR REPLACE TABLE bronze.promotions AS
SELECT * FROM read_csv('{DOSSIER_BRUT}/promotions.csv', all_varchar = true);
