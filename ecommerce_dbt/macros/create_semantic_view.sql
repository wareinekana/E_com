{% macro create_ecommerce_semantic_view() %}
  {% set sql %}
    CREATE OR REPLACE SEMANTIC VIEW DB_E_COM.SEMANTIC.SV_ECOMMERCE_PERFORMANCE
      TABLES (
        commandes AS DB_E_COM.SEMANTIC.FCT_COMMANDES_RENTABILITE
          PRIMARY KEY (commande_id)
          COMMENT = 'Table de faits centrale des commandes et de leur rentabilité nette'
      )
      DIMENSIONS (
        commandes.commande_id AS commande_id COMMENT = 'Identifiant unique de la commande',
        commandes.date_commande AS date_commande COMMENT = 'Date de la commande',
        commandes.canal AS canal COMMENT = 'Canal acquisition (Web, Mobile App, Marketplace)',
        commandes.mode_livraison AS mode_livraison COMMENT = 'Mode de livraison choisi',
        commandes.entrepot_expedition AS entrepot_expedition COMMENT = 'Entrepôt expéditeur',
        commandes.segment_fidelite AS segment_fidelite COMMENT = 'Segment client (Standard, VIP, Nouveau)',
        commandes.transporteur AS transporteur COMMENT = 'Transporteur logistique',
        commandes.anomalie_transport AS anomalie_transport COMMENT = 'Type incident transporteur'
      )
      METRICS (
        commandes.chiffre_affaires_ht AS SUM(commandes.ca_produits_ht) COMMENT = 'Chiffre d affaires produits HT total',
        commandes.marge_nette_totale_ht AS SUM(commandes.marge_nette_ht) COMMENT = 'Marge nette réelle après transport et SAV',
        commandes.cout_transport_total AS SUM(commandes.cout_transporteur_reel) COMMENT = 'Coût transporteur réel cumulé',
        commandes.remboursements_sav_total AS SUM(commandes.montant_rembourse_sav) COMMENT = 'Montant total remboursé en SAV',
        commandes.nombre_commandes AS COUNT(commandes.commande_id) COMMENT = 'Volume total de commandes',
        commandes.delai_moyen_livraison_h AS AVG(commandes.delai_livraison_heures) COMMENT = 'Délai moyen de livraison en heures'
      )
      COMMENT = 'Vue sémantique e-commerce générée automatiquement par dbt';
  {% endset %}

  {% do run_query(sql) %}
  {{ log("SEMANTIC VIEW DB_E_COM.SEMANTIC.SV_ECOMMERCE_PERFORMANCE créée avec succès.", info=True) }}
{% endmacro %}
