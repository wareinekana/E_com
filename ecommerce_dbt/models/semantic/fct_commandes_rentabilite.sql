WITH paniers AS (
    SELECT
        l.commande_id,
        SUM(l.quantite) AS nb_articles,
        SUM(l.montant_ligne_ht) AS ca_produits_ht,
        SUM(l.quantite * a.cout_achat_ht) AS cout_marchandise_ht,
        ROUND(SUM(l.quantite * a.poids_g) / 1000.0, 3) AS poids_total_kg
    FROM {{ ref('stg_lignes_commande') }} l
    INNER JOIN {{ ref('stg_articles') }} a ON l.sku = a.sku
    GROUP BY 1
),

tracking AS (
    SELECT
        commande_id,
        MAX(colis_id) AS colis_id,
        MAX(transporteur) AS transporteur,
        MAX(cout_transporteur_reel) AS cout_transporteur_reel,
        MAX(CASE WHEN statut_scan = 'LIVRE' THEN 1 ELSE 0 END) AS est_livre,
        MAX(CASE WHEN anomalie != 'Aucune' THEN anomalie END) AS anomalie_transport,
        DATEDIFF('hour', MIN(event_timestamp), MAX(event_timestamp)) AS delai_livraison_heures
    FROM {{ ref('stg_colis_events') }}
    GROUP BY 1
),

retours AS (
    SELECT
        commande_id,
        COUNT(*) AS nb_retours,
        SUM(montant_rembourse) AS montant_rembourse_sav,
        MAX(motif_retour) AS motif_retour
    FROM {{ ref('stg_retours_sav') }}
    GROUP BY 1
)

SELECT
    c.commande_id,
    c.date_commande,
    c.date_achat,
    c.canal,
    c.mode_livraison,
    c.entrepot_expedition,
    cl.client_id,
    cl.ville AS ville_client,
    cl.segment_fidelite,
    COALESCE(p.nb_articles, 0) AS nb_articles,
    COALESCE(p.poids_total_kg, 0) AS poids_total_kg,
    COALESCE(p.ca_produits_ht, 0) AS ca_produits_ht,
    c.frais_port_factures,
    COALESCE(p.cout_marchandise_ht, 0) AS cout_marchandise_ht,
    COALESCE(t.cout_transporteur_reel, 0) AS cout_transporteur_reel,
    COALESCE(r.montant_rembourse_sav, 0) AS montant_rembourse_sav,
    ROUND(c.frais_port_factures - COALESCE(t.cout_transporteur_reel, 0), 2) AS marge_transport_ht,
    ROUND(
        COALESCE(p.ca_produits_ht, 0)
        + c.frais_port_factures
        - COALESCE(p.cout_marchandise_ht, 0)
        - COALESCE(t.cout_transporteur_reel, 0)
        - COALESCE(r.montant_rembourse_sav, 0),
    2) AS marge_nette_ht,
    t.colis_id,
    COALESCE(t.transporteur, 'Non assigné') AS transporteur,
    COALESCE(t.est_livre, 0) AS est_livre,
    t.delai_livraison_heures,
    COALESCE(t.anomalie_transport, 'Aucune') AS anomalie_transport,
    COALESCE(r.nb_retours, 0) AS nb_retours,
    COALESCE(r.motif_retour, 'Aucun') AS motif_retour
FROM {{ ref('stg_commandes') }} c
LEFT JOIN {{ ref('stg_clients') }} cl ON c.client_id = cl.client_id
LEFT JOIN paniers p ON c.commande_id = p.commande_id
LEFT JOIN tracking t ON c.commande_id = t.commande_id
LEFT JOIN retours r ON c.commande_id = r.commande_id
