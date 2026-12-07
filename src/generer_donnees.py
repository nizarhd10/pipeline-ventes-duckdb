"""Génère les fichiers bruts : magasins, produits, promotions et ventes 2025."""

import csv
import os
import random
from datetime import date, timedelta

random.seed(2025)

DOSSIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "brut")

VILLES = {
    "Occitanie": ["Toulouse", "Toulouse", "Toulouse", "Blagnac", "Colomiers", "Montauban", "Albi", "Montpellier"],
    "Île-de-France": ["Paris", "Versailles", "Créteil"],
    "Auvergne-Rhône-Alpes": ["Lyon", "Grenoble"],
    "Nouvelle-Aquitaine": ["Bordeaux", "Pau"],
    "Provence-Alpes-Côte d'Azur": ["Marseille", "Nice"],
}
CATEGORIES = {
    "Épicerie": (1.0, 8.0), "Boissons": (0.8, 15.0), "Frais": (1.2, 9.0),
    "Fruits et légumes": (0.9, 6.0), "Hygiène": (1.5, 12.0),
    "Entretien": (2.0, 14.0), "Surgelés": (2.0, 11.0),
}
TAILLE = {"Hypermarché": 2.0, "Supermarché": 1.0, "Proximité": 0.45}


def ecrire_csv(nom, entetes, lignes):
    chemin = os.path.join(DOSSIER, nom)
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(entetes)
        w.writerows(lignes)


def creer_magasins(n=25):
    magasins = []
    for i in range(1, n + 1):
        region = "Occitanie" if random.random() < 0.5 else random.choice(list(VILLES)[1:])
        ville = random.choice(VILLES[region])
        fmt = random.choices(list(TAILLE), weights=[2, 5, 3])[0]
        magasins.append((f"M{i:03d}", f"{fmt} {ville} {i}", ville, region, fmt))
    ecrire_csv("magasins.csv", ["code_magasin", "nom", "ville", "region", "format"], magasins)
    return magasins


def creer_produits(n=300):
    produits = []
    for i in range(1, n + 1):
        categorie = random.choice(list(CATEGORIES))
        prix = round(random.uniform(*CATEGORIES[categorie]), 2)
        marque = random.choice(["Marque distributeur", "Marque nationale", "Premier prix"])
        produits.append((f"P{i:04d}", f"{categorie} article {i}", categorie, marque, prix))
    ecrire_csv("produits.csv", ["code_produit", "libelle", "categorie", "marque", "prix_catalogue"], produits)
    return produits


def creer_promotions(codes_produits, n=60):
    promotions = []
    for i in range(1, n + 1):
        debut = date(2025, 1, 15) + timedelta(days=random.randint(0, 320))
        fin = debut + timedelta(days=random.choice([6, 9, 13]))
        promotions.append((
            f"PROMO{i:03d}", random.choice(codes_produits), debut, fin,
            random.choice([10, 15, 20, 25, 30, 40]),
            random.choice(["Remise immédiate", "Prix barré", "Offre fidélité"]),
        ))
    ecrire_csv("promotions.csv",
               ["code_promo", "code_produit", "date_debut", "date_fin", "remise_pct", "mecanique"], promotions)
    return promotions


def ajouter_erreurs(lignes, mois):
    """Erreurs fréquentes dans des fichiers réels."""
    for l in random.sample(lignes, len(lignes) // 200):
        l[5] = random.choice([0, -1, -2])                    # quantité invalide
    for l in random.sample(lignes, len(lignes) // 500):
        l[4] = f"P{random.randint(9000, 9999)}"              # produit inconnu
    for l in random.sample(lignes, len(lignes) // 1000):
        l[3] = "M999"                                        # magasin inconnu
    for l in random.sample(lignes, len(lignes) // 400):
        l[6] = ""                                            # prix manquant
    if mois in (3, 9):
        for l in lignes:                                     # format de date différent
            a, m, j = l[2].split("-")
            l[2] = f"{j}/{m}/{a}"
    lignes += [list(l) for l in random.sample(lignes, len(lignes) // 100)]   # doublons
    random.shuffle(lignes)


def creer_ventes(magasins, produits, promotions):
    prix = {p[0]: p[4] for p in produits}
    codes = list(prix)
    popularite = [random.paretovariate(1.2) for _ in codes]
    id_ligne, total = 0, 0

    for mois in range(1, 13):
        lignes = []
        jour = date(2025, mois, 1)
        while jour.month == mois:
            remises = {p[1]: p[4] for p in promotions if p[2] <= jour <= p[3]}
            poids = [w * (1 + remises[c] / 12 * random.uniform(0.7, 1.3)) if c in remises else w
                     for c, w in zip(codes, popularite)]
            effet = (1.4 if jour.weekday() == 5 else 0.6 if jour.weekday() == 6 else 1.0) \
                * (1.35 if mois == 12 else 0.85 if mois in (1, 2) else 1.0)

            for code_magasin, _, _, _, fmt in magasins:
                nb_tickets = int(70 * TAILLE[fmt] * effet * random.uniform(0.8, 1.2))
                for t in range(nb_tickets):
                    ticket = f"T{jour:%Y%m%d}{code_magasin}{t:04d}"
                    for _ in range(random.randint(1, 4)):
                        id_ligne += 1
                        produit = random.choices(codes, weights=poids)[0]
                        quantite = random.choices([1, 2, 3, 4, 6], weights=[60, 22, 9, 6, 3])[0]
                        prix_vente = round(prix[produit] * (1 - remises.get(produit, 0) / 100), 2)
                        lignes.append([id_ligne, ticket, jour.isoformat(), code_magasin, produit, quantite, prix_vente])
            jour += timedelta(days=1)

        ajouter_erreurs(lignes, mois)
        ecrire_csv(f"ventes/ventes_2025_{mois:02d}.csv",
                   ["id_ligne", "id_ticket", "date_vente", "code_magasin", "code_produit", "quantite", "prix_unitaire"],
                   lignes)
        total += len(lignes)
    return total


if __name__ == "__main__":
    magasins = creer_magasins()
    produits = creer_produits()
    promotions = creer_promotions([p[0] for p in produits])
    total = creer_ventes(magasins, produits, promotions)
    print(f"{len(magasins)} magasins, {len(produits)} produits, {len(promotions)} promotions, "
          f"{total:_} lignes de ventes".replace("_", " "))
