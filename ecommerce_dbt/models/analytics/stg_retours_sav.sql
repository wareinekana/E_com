SELECT
    TRIM(retour_id) AS retour_id,
    TRIM(commande_id) AS commande_id,
    TRIM(sku) AS sku,
    TRIM(motif_retour) AS motif_retour,
    COALESCE(CAST(montant_rembourse AS FLOAT), 0) AS montant_rembourse,
    CAST(date_demande AS DATE) AS date_demande
FROM {{ source('raw_ecommerce', 'retours_sav') }}
WHERE retour_id IS NOT NULL
