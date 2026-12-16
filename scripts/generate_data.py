import os
import random
from datetime import datetime, timedelta
import pandas as pd
import boto3
from botocore.exceptions import ClientError
from sqlalchemy import create_engine
from dotenv import load_dotenv

# Charge les identifiants depuis le fichier .env
load_dotenv()

PG_USER = os.getenv("POSTGRES_USER", "erp_user")
PG_PASS = os.getenv("POSTGRES_PASSWORD", "erp_password")
PG_DB = os.getenv("POSTGRES_DB", "supply_chain_erp")
MINIO_USER = os.getenv("MINIO_ROOT_USER", "admin_minio")
MINIO_PASS = os.getenv("MINIO_ROOT_PASSWORD", "password_minio123")
BUCKET_NAME = "datalake-supply-chain"

print("1. Génération des données ERP (PostgreSQL)...")
random.seed(42)

entrepots = pd.DataFrame([
    {"entrepot_id": f"ENT-{i:02d}", "ville": v, "region": r, "latitude": lat, "longitude": lon}
    for i, (v, r, lat, lon) in enumerate([
        ("Lyon", "Auvergne-Rhône-Alpes", 45.7640, 4.8357),
        ("Lille", "Hauts-de-France", 50.6292, 3.0573),
        ("Bordeaux", "Nouvelle-Aquitaine", 44.8378, -0.5792),
        ("Marseille", "Provence-Alpes-Côte d'Azur", 43.2965, 5.3698),
        ("Nantes", "Pays de la Loire", 47.2184, -1.5536),
    ], 1)
])

fournisseurs = pd.DataFrame([
    {"fournisseur_id": f"FOU-{i:02d}", "nom": f"Fournisseur_{i}", "pays": p, "score_fiabilite": round(random.uniform(75, 99), 1)}
    for i, p in enumerate(["France", "Allemagne", "Espagne", "Italie", "Pays-Bas", "Pologne"], 1)
])

categories = ["Frais", "Surgelé", "Épicerie", "Électronique", "Textile"]
produits = pd.DataFrame([
    {
        "produit_id": f"PRD-{i:03d}",
        "nom_produit": f"Article_{i:03d}",
        "categorie": random.choice(categories),
        "fournisseur_id": random.choice(fournisseurs["fournisseur_id"]),
        "prix_unitaire": round(random.uniform(15, 250), 2),
        "cout_achat": round(random.uniform(8, 140), 2),
        "stock_actuel": random.randint(5, 500),
        "seuil_alerte": random.randint(20, 80),
    }
    for i in range(1, 51)
])

base_date = datetime(2026, 1, 1)
commandes_list = []
for i in range(1, 2501):
    d_cmd = base_date + timedelta(days=random.randint(0, 330))
    d_prev = d_cmd + timedelta(days=random.randint(2, 7))
    statut = random.choices(["Livrée", "En transit", "En préparation", "Retardée"], weights=[75, 12, 8, 5])[0]
    d_reel = (d_prev + timedelta(days=random.choice([0, 0, 1, 2, -1]))) if statut in ["Livrée", "Retardée"] else None
    commandes_list.append({
        "commande_id": f"CMD-{i:05d}",
        "date_commande": d_cmd.strftime("%Y-%m-%d"),
        "date_livraison_prevue": d_prev.strftime("%Y-%m-%d"),
        "date_livraison_reelle": d_reel.strftime("%Y-%m-%d") if d_reel else None,
        "statut": statut,
        "client_segment": random.choice(["B2B", "B2C", "Grande Distribution"]),
        "canal_vente": random.choice(["Web", "EDI", "Commercial"]),
        "produit_id": random.choice(produits["produit_id"]),
        "entrepot_id": random.choice(entrepots["entrepot_id"]),
        "quantite": random.randint(1, 50),
        "remise_pct": random.choice([0, 0, 5, 10, 15]),
    })
commandes = pd.DataFrame(commandes_list)

engine = create_engine(f"postgresql://{PG_USER}:{PG_PASS}@localhost:5432/{PG_DB}")
entrepots.to_sql("entrepots", engine, if_exists="replace", index=False)
fournisseurs.to_sql("fournisseurs", engine, if_exists="replace", index=False)
produits.to_sql("produits", engine, if_exists="replace", index=False)
commandes.to_sql("commandes", engine, if_exists="replace", index=False)
print("   -> 4 tables ERP insérées dans PostgreSQL.")

print("2. Génération des 10 000 relevés IoT (Parquet) et envoi vers MinIO...")
transporteurs = ["DHL Freight", "DB Schenker", "Geodis", "XPO Logistics", "Kuehne+Nagel"]
incidents = ["Aucun", "Aucun", "Aucun", "Aucun", "Trafic dense", "Panne frigorifique", "Contrôle douanier", "Météo"]

iot_list = []
for j in range(1, 10001):
    cmd_id = f"CMD-{random.randint(1, 2500):05d}"
    inc = random.choice(incidents)
    iot_list.append({
        "releve_id": f"IOT-{j:06d}",
        "commande_id": cmd_id,
        "timestamp_releve": (base_date + timedelta(days=random.randint(0, 330), hours=random.randint(0, 23))).isoformat(),
        "transporteur": random.choice(transporteurs),
        "temperature_conteneur_c": round(random.uniform(-18.0, 24.0), 1),
        "retard_minutes": 0 if inc == "Aucun" else random.randint(15, 240),
        "cout_transport_eur": round(random.uniform(12.0, 85.0), 2),
        "incident_type": inc,
    })
df_iot = pd.DataFrame(iot_list)
local_parquet = "/tmp/logs_transport_iot.parquet"
df_iot.to_parquet(local_parquet, index=False)

s3 = boto3.client(
    "s3",
    endpoint_url="http://localhost:9000",
    aws_access_key_id=MINIO_USER,
    aws_secret_access_key=MINIO_PASS,
)

# Création automatique du bucket datalake-supply-chain s'il n'existe pas
try:
    s3.head_bucket(Bucket=BUCKET_NAME)
except ClientError:
    s3.create_bucket(Bucket=BUCKET_NAME)
    print(f"   -> Bucket '{BUCKET_NAME}' créé dans MinIO.")

s3.upload_file(local_parquet, BUCKET_NAME, "iot_transport/logs_transport_iot.parquet")
print("   -> Fichier 'iot_transport/logs_transport_iot.parquet' uploadé avec succès.")