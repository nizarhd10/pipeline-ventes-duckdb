# Pipeline de données retail et analyse des promotions

Pipeline de données pour une enseigne de grande distribution (25 magasins, dont plusieurs à Toulouse et en Occitanie) : **1,5 million de lignes de tickets** traitées en moins de 5 secondes, de la réception des fichiers bruts jusqu'aux indicateurs.

Question métier : **les promotions font-elles vraiment vendre plus, et à quel coût ?**

`Python` · `DuckDB` · `SQL` · `Parquet` · `pytest` · `matplotlib`

---

## Architecture

```
 Fichiers CSV          BRONZE              SILVER                   GOLD
 (1 par mois)   ──►   données brutes  ──►  typées, nettoyées   ──►  modèle en étoile
 + magasins           (traçabilité :       doublons retirés          + indicateurs
 + produits            fichier source,     lignes invalides          (CA, panier moyen,
 + promotions          date de chargement) mises de côté             efficacité des promos)
                                           avec leur motif
                                                  │
                                                  ▼
                                      Contrôles qualité automatiques
                                      (le pipeline s'arrête si une règle échoue)
```

| Couche | Fichier | Contenu |
|---|---|---|
| Bronze | `sql/01_bronze.sql` | Les fichiers chargés tels quels, en texte, avec leur nom d'origine |
| Silver | `sql/02_silver.sql` | Typage, harmonisation des dates, suppression des doublons, rejets avec motif |
| Gold | `sql/03_gold.sql` | `fait_ventes`, `dim_magasin`, `dim_produit`, `dim_date`, `kpi_mensuel`, `kpi_promotions` |

## Qualité des données

Les fichiers reçus contiennent des erreurs courantes : doublons, quantités négatives, produits ou magasins inconnus, prix manquants, deux formats de date (`2025-03-14` et `14/03/2025`).

| | Lignes |
|---|---:|
| Lignes reçues | 1 515 339 |
| Doublons supprimés | 14 997 |
| Lignes rejetées | 15 669 |
| **Lignes valides** | **1 484 673** |

Motifs de rejet : quantité invalide (7 497), prix manquant (3 728), produit inconnu (2 959), magasin inconnu (1 485). Le détail est dans `resultats/rapport_rejets.csv`.

**Contrôles automatiques** à chaque exécution :
- aucun doublon dans les ventes validées
- aucune quantité nulle ou négative
- aucune vente rattachée à un magasin inconnu
- une ligne de fait par vente valide
- toutes les dates en 2025
- bilan complet : lignes reçues = valides + rejetées + doublons

## Résultats

**2025 :** 16,9 M€ de chiffre d'affaires, 599 000 tickets, panier moyen de 28,23 €. Toulouse est la première ville (2,9 M€).

![CA mensuel](resultats/ca_mensuel.png)

**Promotions :** pour chacune des 60 opérations, les ventes quotidiennes pendant la promotion sont comparées à celles des 28 jours précédents.

![Effet des promotions](resultats/effet_promotions.png)

| Remise | Hausse des volumes | Coût de la remise (% du CA promo) |
|---|---:|---:|
| -10 % | +82 % | 11 % |
| -20 % | +174 % | 25 % |
| -30 % | +253 % | 43 % |
| -40 % | +335 % | 67 % |

Plus la remise est forte, plus les volumes montent, mais le coût grimpe encore plus vite. Au-delà de -30 %, la remise absorbe une grande partie du chiffre d'affaires généré. Le détail par opération est dans `resultats/kpi_promotions.csv`.

## Lancer le projet

```bash
pip install -r requirements.txt
python src/generer_donnees.py   # crée les fichiers bruts (~20 s)
python src/pipeline.py          # bronze -> silver -> gold + contrôles (~5 s)
python src/graphiques.py        # graphiques
pytest                          # tests
```

La base DuckDB (`data/ventes.duckdb`) et les exports Parquet de la couche gold sont prêts à être branchés sur Power BI.

## Structure

```
├── sql/
│   ├── 01_bronze.sql
│   ├── 02_silver.sql
│   └── 03_gold.sql
├── src/
│   ├── generer_donnees.py
│   ├── pipeline.py
│   └── graphiques.py
├── tests/test_pipeline.py
├── resultats/              # indicateurs (CSV), rapport des rejets, graphiques
└── requirements.txt
```

## Données

Les données sont fictives, générées par `src/generer_donnees.py`. Elles reproduisent des comportements réalistes : saisonnalité (pic en décembre), activité plus forte le samedi, effet des remises sur les volumes, erreurs dans les fichiers.
