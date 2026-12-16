SELECT
    TRIM(sku) AS sku,
    TRIM(libelle) AS libelle,
    TRIM(categorie) AS categorie,
    TRIM(marque) AS marque,
    CAST(cout_achat_ht AS FLOAT) AS cout_achat_ht,
    CAST(prix_catalogue_ht AS FLOAT) AS prix_catalogue_ht,
    CAST(poids_g AS INT) AS poids_g
FROM {{ source('raw_ecommerce', 'articles') }}
WHERE sku IS NOT NULL
