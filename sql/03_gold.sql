-- Gold : modèle en étoile et indicateurs

CREATE SCHEMA IF NOT EXISTS gold;

CREATE OR REPLACE TABLE gold.dim_magasin AS
SELECT * FROM silver.magasins;

CREATE OR REPLACE TABLE gold.dim_produit AS
SELECT * FROM silver.produits;

CREATE OR REPLACE TABLE gold.dim_date AS
SELECT
    d::DATE AS date,
    year(d) AS annee,
    month(d) AS mois,
    ['Janvier', 'Février', 'Mars', 'Avril', 'Mai', 'Juin', 'Juillet',
     'Août', 'Septembre', 'Octobre', 'Novembre', 'Décembre'][month(d)] AS nom_mois,
    isodow(d) AS jour_semaine,
    isodow(d) IN (6, 7) AS week_end
FROM generate_series(DATE '2025-01-01', DATE '2025-12-31', INTERVAL 1 DAY) t(d);

CREATE OR REPLACE TABLE gold.fait_ventes AS
SELECT
    v.id_ligne,
    v.id_ticket,
    v.date_vente AS date,
    v.code_magasin,
    v.code_produit,
    v.quantite,
    v.prix_unitaire,
    v.quantite * v.prix_unitaire AS chiffre_affaires,
    v.quantite * (p.prix_catalogue - v.prix_unitaire) AS montant_remise,
    (SELECT min(pr.code_promo) FROM silver.promotions pr
     WHERE pr.code_produit = v.code_produit
       AND v.date_vente BETWEEN pr.date_debut AND pr.date_fin) AS code_promo
FROM silver.ventes v
JOIN silver.produits p USING (code_produit);

-- Ventes par mois et par région
CREATE OR REPLACE TABLE gold.kpi_mensuel AS
SELECT d.mois, d.nom_mois, m.region,
       round(sum(f.chiffre_affaires), 2) AS chiffre_affaires,
       count(DISTINCT f.id_ticket) AS nb_tickets,
       round(sum(f.chiffre_affaires) / count(DISTINCT f.id_ticket), 2) AS panier_moyen
FROM gold.fait_ventes f
JOIN gold.dim_date d USING (date)
JOIN gold.dim_magasin m USING (code_magasin)
GROUP BY ALL
ORDER BY d.mois, m.region;

-- Efficacité des promotions :
-- ventes par jour pendant la promo vs les 28 jours précédents
CREATE OR REPLACE TABLE gold.kpi_promotions AS
WITH quotidien AS (
    SELECT code_produit, date, sum(quantite) AS quantite, sum(chiffre_affaires) AS ca, sum(montant_remise) AS remise
    FROM gold.fait_ventes
    GROUP BY ALL
),
comparaison AS (
    SELECT
        pr.code_promo, pr.code_produit, p.categorie, pr.mecanique, pr.remise_pct,
        pr.date_debut, pr.date_fin,
        sum(q.quantite) FILTER (WHERE q.date BETWEEN pr.date_debut AND pr.date_fin)
            / any_value(date_diff('day', pr.date_debut, pr.date_fin) + 1) AS qte_jour_promo,
        sum(q.quantite) FILTER (WHERE q.date BETWEEN pr.date_debut - 28 AND pr.date_debut - 1)
            / 28.0 AS qte_jour_avant,
        sum(q.ca) FILTER (WHERE q.date BETWEEN pr.date_debut AND pr.date_fin) AS ca_promo,
        sum(q.remise) FILTER (WHERE q.date BETWEEN pr.date_debut AND pr.date_fin) AS cout_remise
    FROM silver.promotions pr
    JOIN silver.produits p USING (code_produit)
    LEFT JOIN quotidien q ON q.code_produit = pr.code_produit
    GROUP BY pr.code_promo, pr.code_produit, p.categorie, pr.mecanique, pr.remise_pct, pr.date_debut, pr.date_fin
)
SELECT *,
    round(qte_jour_promo / qte_jour_avant - 1, 3) AS hausse_volume,
    round(cout_remise / ca_promo, 3) AS part_remise_dans_ca
FROM comparaison
ORDER BY hausse_volume DESC;
