SELECT
    TRIM(event_id) AS event_id,
    TRIM(commande_id) AS commande_id,
    TRIM(colis_id) AS colis_id,
    TRIM(transporteur) AS transporteur,
    TRIM(statut_scan) AS statut_scan,
    TRIM(lieu_scan) AS lieu_scan,
    CAST(event_timestamp AS TIMESTAMP_NTZ) AS event_timestamp,
    CAST(poids_colis_kg AS FLOAT) AS poids_colis_kg,
    COALESCE(CAST(cout_transporteur_reel AS FLOAT), 0) AS cout_transporteur_reel,
    COALESCE(TRIM(anomalie), 'Aucune') AS anomalie
FROM {{ source('raw_ecommerce', 'colis_events') }}
WHERE event_id IS NOT NULL
