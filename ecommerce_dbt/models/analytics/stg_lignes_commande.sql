SELECT
    TRIM(ligne_id) AS ligne_id,
    TRIM(commande_id) AS commande_id,
    TRIM(sku) AS sku,
    CAST(quantite AS INT) AS quantite,
    CAST(prix_unitaire_applique AS FLOAT) AS prix_unitaire_applique,
    ROUND(CAST(quantite AS INT) * CAST(prix_unitaire_applique AS FLOAT), 2) AS montant_ligne_ht
FROM {{ source('raw_ecommerce', 'lignes_commande') }}
WHERE ligne_id IS NOT NULL
