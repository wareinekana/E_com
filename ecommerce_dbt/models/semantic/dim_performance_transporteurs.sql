SELECT
    transporteur,
    mode_livraison,
    COUNT(*) AS total_expeditions,
    SUM(est_livre) AS expeditions_livrees,
    ROUND(100.0 * SUM(est_livre) / NULLIF(COUNT(*), 0), 2) AS taux_livraison_pct,
    SUM(CASE WHEN anomalie_transport != 'Aucune' THEN 1 ELSE 0 END) AS nb_anomalies,
    ROUND(100.0 * SUM(CASE WHEN anomalie_transport != 'Aucune' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS taux_anomalie_pct,
    ROUND(AVG(delai_livraison_heures), 1) AS delai_moyen_heures,
    ROUND(AVG(cout_transporteur_reel), 2) AS cout_moyen_transport_ht,
    ROUND(SUM(marge_transport_ht), 2) AS marge_transport_cumulee_ht
FROM {{ ref('fct_commandes_rentabilite') }}
WHERE transporteur != 'Non assigné'
GROUP BY 1, 2
