import os
import random
from datetime import datetime, timedelta
import pandas as pd
import boto3
from botocore.exceptions import ClientError
from sqlalchemy import create_engine
from dotenv import load_dotenv
from faker import Faker

load_dotenv()
fake = Faker("fr_FR")
Faker.seed(42)
random.seed(42)

PG_USER = os.getenv("POSTGRES_USER", "erp_user")
PG_PASS = os.getenv("POSTGRES_PASSWORD", "erp_password")
PG_DB = os.getenv("POSTGRES_DB", "E_com_erp")
MINIO_USER = os.getenv("MINIO_ROOT_USER", "admin_minio")
MINIO_PASS = os.getenv("MINIO_ROOT_PASSWORD", "password_minio123")
BUCKET_NAME = "e-com"

print("1. Génération du référentiel E-Commerce (PostgreSQL)...")

# 1. Clients (800 clients)
villes = ["Paris", "Lyon", "Marseille", "Toulouse", "Bordeaux", "Nantes", "Lille", "Strasbourg", "Rennes", "Montpellier"]
clients = pd.DataFrame([
    {
        "client_id": f"CLI-{i:04d}",
        "nom_complet": fake.name(),
        "email": fake.email(),
        "ville": random.choice(villes),
        "segment_fidelite": random.choices(["Standard", "VIP", "Nouveau"], weights=[60, 20, 20])[0],
        "date_inscription": fake.date_between(start_date="-2y", end_date="-1m").isoformat(),
    }
    for i in range(1, 801)
])

# 2. Catalogue Articles (18 références réalistes)
catalogue = [
    ("SKU-101", "Écouteurs Sans Fil ANC Pro", "Audio", "SoundCore", 42.0, 119.0, 180),
    ("SKU-102", "Enceinte Nomade 360°", "Audio", "SoundCore", 28.0, 79.0, 650),
    ("SKU-103", "Barre de Son Compacte TV", "Audio", "SonicLab", 75.0, 189.0, 2400),
    ("SKU-201", "Cafetière Filtre Isotherme", "Cuisine", "BaristaHome", 26.0, 65.0, 1900),
    ("SKU-202", "Robot Pâtissier 1200W", "Cuisine", "ChefMix", 110.0, 249.0, 6800),
    ("SKU-203", "Mixeur Plongeant Inox", "Cuisine", "ChefMix", 16.0, 44.0, 950),
    ("SKU-204", "Carafe Filtrante Verre 2.5L", "Cuisine", "PureWater", 12.0, 34.0, 1200),
    ("SKU-301", "Montre Connectée Multisport", "Tech & Sport", "PulseFit", 55.0, 149.0, 90),
    ("SKU-302", "Balance Impédancemètre Wi-Fi", "Tech & Sport", "PulseFit", 19.0, 49.0, 1600),
    ("SKU-303", "Lampe Frontale Trail 800 lm", "Tech & Sport", "PeakGear", 17.0, 45.0, 140),
    ("SKU-401", "Sac à Dos Ordinateur 16p", "Bagagerie", "UrbanMove", 22.0, 59.0, 820),
    ("SKU-402", "Valise Cabine Rigide 40L", "Bagagerie", "UrbanMove", 38.0, 99.0, 2900),
    ("SKU-403", "Trousse de Toilette Suspendue", "Bagagerie", "UrbanMove", 8.0, 24.0, 250),
    ("SKU-501", "Purificateur d'Air Chambre", "Maison", "AeroClean", 48.0, 129.0, 3400),
    ("SKU-502", "Lampe de Chevet Tactile Bois", "Maison", "Lumina", 14.0, 39.0, 750),
    ("SKU-503", "Plaid Polaire Doux 150x200", "Maison", "Cocoon", 11.0, 32.0, 1100),
]
articles = pd.DataFrame([
    {
        "sku": sku, "libelle": lib, "categorie": cat, "marque": mrq,
        "cout_achat_ht": cout, "prix_catalogue_ht": prix, "poids_g": poids
    }
    for sku, lib, cat, mrq, cout, prix, poids in catalogue
])
art_lookup = articles.set_index("sku").to_dict("index")

# 3. Commandes & Lignes de commande (2 000 commandes, 1 à 4 articles par panier)
base_date = datetime(2026, 1, 1)
entrepots = ["HUB-PARIS-NORD", "HUB-LYON-EST", "HUB-BORDEAUX-SUD"]
canaux = ["Site Web", "App iOS", "App Android"]

commandes_rows = []
lignes_rows = []
ligne_seq = 1

for c_idx in range(1, 2001):
    cmd_id = f"ORD-{c_idx:05d}"
    d_achat = base_date + timedelta(days=random.randint(0, 320), hours=random.randint(7, 22))
    mode_liv = random.choices(["Domicile Standard", "Express 24h", "Point Relais"], weights=[50, 25, 25])[0]
    frais_port = 0.0 if mode_liv == "Point Relais" else (9.90 if mode_liv == "Express 24h" else 4.90)

    commandes_rows.append({
        "commande_id": cmd_id,
        "client_id": random.choice(clients["client_id"]),
        "entrepot_expedition": random.choice(entrepots),
        "date_achat": d_achat.strftime("%Y-%m-%d %H:%M:%S"),
        "canal": random.choice(canaux),
        "mode_livraison": mode_liv,
        "frais_port_factures": frais_port,
    })

    # Sélection de 1 à 4 articles distincts dans le panier
    nb_lignes = random.choices([1, 2, 3, 4], weights=[55, 28, 12, 5])[0]
    skus_panier = random.sample(list(art_lookup.keys()), nb_lignes)
    remise = random.choices([0.0, 0.10, 0.15], weights=[75, 15, 10])[0]

    for sku in skus_panier:
        qte = random.choices([1, 2, 3], weights=[80, 15, 5])[0]
        prix_u = round(art_lookup[sku]["prix_catalogue_ht"] * (1 - remise), 2)
        lignes_rows.append({
            "ligne_id": f"LIG-{ligne_seq:06d}",
            "commande_id": cmd_id,
            "sku": sku,
            "quantite": qte,
            "prix_unitaire_applique": prix_u,
        })
        ligne_seq += 1

commandes = pd.DataFrame(commandes_rows)
lignes_commande = pd.DataFrame(lignes_rows)

# 4. Retours SAV (~8 % des lignes de commande)
motifs = ["Taille / Modèle ne convient pas", "Produit défectueux à réception", "Colis abîmé pendant le transport", "Article non conforme à la photo", "Changement d'avis"]
retours_rows = []
lignes_echantillon = lignes_commande.sample(frac=0.08, random_state=42)
cmd_date_map = commandes.set_index("commande_id")["date_achat"].to_dict()

for r_idx, (_, row) in enumerate(lignes_echantillon.iterrows(), 1):
    d_cmd = datetime.strptime(cmd_date_map[row["commande_id"]], "%Y-%m-%d %H:%M:%S")
    d_ret = d_cmd + timedelta(days=random.randint(4, 21))
    retours_rows.append({
        "retour_id": f"RET-{r_idx:04d}",
        "commande_id": row["commande_id"],
        "sku": row["sku"],
        "motif_retour": random.choice(motifs),
        "montant_rembourse": round(row["prix_unitaire_applique"] * row["quantite"], 2),
        "date_demande": d_ret.strftime("%Y-%m-%d"),
    })
retours_sav = pd.DataFrame(retours_rows)

engine = create_engine(f"postgresql://{PG_USER}:{PG_PASS}@localhost:5432/{PG_DB}")
clients.to_sql("clients", engine, if_exists="replace", index=False)
articles.to_sql("articles", engine, if_exists="replace", index=False)
commandes.to_sql("commandes", engine, if_exists="replace", index=False)
lignes_commande.to_sql("lignes_commande", engine, if_exists="replace", index=False)
retours_sav.to_sql("retours_sav", engine, if_exists="replace", index=False)
print("   -> 5 tables insérées dans PostgreSQL (clients, articles, commandes, lignes_commande, retours_sav).")

print("2. Génération des événements de tracking colis (MinIO Parquet)...")
# Calcul du poids total par commande pour tarifer le transporteur de façon réaliste
lignes_avec_poids = lignes_commande.merge(articles[["sku", "poids_g"]], on="sku")
lignes_avec_poids["poids_ligne_kg"] = (lignes_avec_poids["poids_g"] * lignes_avec_poids["quantite"]) / 1000.0
poids_par_cmd = lignes_avec_poids.groupby("commande_id")["poids_ligne_kg"].sum().to_dict()
retours_cmd_set = set(retours_sav[retours_sav["motif_retour"] == "Colis abîmé pendant le transport"]["commande_id"])

events_rows = []
event_seq = 1
hubs_transit = ["Hub Chilly-Mazarin", "Hub Corbas", "Hub Lesquin", "Hub Cestas", "Agence Locale"]

for _, cmd in commandes.iterrows():
    cmd_id = cmd["commande_id"]
    colis_id = f"PKG-{cmd_id.split('-')[1]}"
    d0 = datetime.strptime(cmd["date_achat"], "%Y-%m-%d %H:%M:%S")
    poids_kg = round(poids_par_cmd.get(cmd_id, 1.0), 2)

    if cmd["mode_livraison"] == "Express 24h":
        transp = random.choice(["Chronopost", "DHL Express"])
        tarif_base = 8.50
    elif cmd["mode_livraison"] == "Point Relais":
        transp = "Mondial Relay"
        tarif_base = 3.80
    else:
        transp = random.choice(["Colissimo", "DPD"])
        tarif_base = 5.20

    cout_reel = round(tarif_base + poids_kg * 0.75, 2)
    a_un_incident = (cmd_id in retours_cmd_set) or (random.random() < 0.07)
    anomalie = "Colis endommagé" if cmd_id in retours_cmd_set else (random.choice(["Retard tri", "Destinataire absent", "Adresse imprécise"]) if a_un_incident else "Aucune")

    # Séquence chronologique réaliste d'étapes pour chaque colis
    etapes = [
        ("PREPARATION_ENTREPOT", cmd["entrepot_expedition"], 3, "Aucune"),
        ("TRANSIT_HUB", random.choice(hubs_transit), 18, anomalie if a_un_incident else "Aucune"),
        ("LIVRE", "Destination finale", 32 if cmd["mode_livraison"] == "Express 24h" else (72 if a_un_incident else 48), "Aucune"),
    ]
    # 5 % des commandes les plus récentes sont encore en cours de livraison
    if d0 > datetime(2026, 11, 15):
        etapes = etapes[:2]

    for statut_scan, lieu, heures_apres, anom in etapes:
        events_rows.append({
            "event_id": f"EVT-{event_seq:06d}",
            "commande_id": cmd_id,
            "colis_id": colis_id,
            "transporteur": transp,
            "statut_scan": statut_scan,
            "lieu_scan": lieu,
            "event_timestamp": (d0 + timedelta(hours=heures_apres)).isoformat(),
            "poids_colis_kg": poids_kg,
            "cout_transporteur_reel": cout_reel,
            "anomalie": anom,
        })
        event_seq += 1

df_events = pd.DataFrame(events_rows)
local_parquet = "/tmp/colis_events.parquet"
df_events.to_parquet(local_parquet, index=False)

s3 = boto3.client(
    "s3",
    endpoint_url="http://localhost:9000",
    aws_access_key_id=MINIO_USER,
    aws_secret_access_key=MINIO_PASS,
)
try:
    s3.head_bucket(Bucket=BUCKET_NAME)
except ClientError:
    s3.create_bucket(Bucket=BUCKET_NAME)

s3.upload_file(local_parquet, BUCKET_NAME, "tracking/colis_events.parquet")
print(f"   -> {len(df_events)} événements de tracking uploadés dans 'tracking/colis_events.parquet'.")