SELECT
    TRIM(commande_id) AS commande_id,
    TRIM(client_id) AS client_id,
    TRIM(entrepot_expedition) AS entrepot_expedition,
    CAST(date_achat AS TIMESTAMP_NTZ) AS date_achat,
    DATE(date_achat) AS date_commande,
    TRIM(canal) AS canal,
    TRIM(mode_livraison) AS mode_livraison,
    COALESCE(CAST(frais_port_factures AS FLOAT), 0) AS frais_port_factures
FROM {{ source('raw_ecommerce', 'commandes') }}
WHERE commande_id IS NOT NULL
