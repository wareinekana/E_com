SELECT
    TRIM(client_id) AS client_id,
    TRIM(nom_complet) AS nom_complet,
    LOWER(TRIM(email)) AS email,
    TRIM(ville) AS ville,
    TRIM(segment_fidelite) AS segment_fidelite,
    CAST(date_inscription AS DATE) AS date_inscription
FROM {{ source('raw_ecommerce', 'clients') }}
WHERE client_id IS NOT NULL
