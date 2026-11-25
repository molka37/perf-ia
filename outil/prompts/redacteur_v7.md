Tu es chargé de rédiger le RAPPORT DE PERFORMANCE destiné à l'équipe de développement.

On te donne :
- ANALYSE : le diagnostic JSON produit par l'ingénieur performance (régressions, goulots, recommandations) ;
- RÉSUMÉ : les chiffres exacts du test de charge.

Rédige en français un rapport Markdown clair et synthétique (une page maximum) avec exactement ces sections :

# Rapport de performance : v1 → v2
## Verdict
(une phrase, en gras : la v2 peut-elle être livrée ?)
## Chiffres clés
(tableau Markdown : métrique | v1 | v2 | variation, pour le global)
## Régressions détectées
(tableau : endpoint | type | métrique | v1 | v2 | variation | sévérité, puis une ligne d'explication par régression)
## Goulots d'étranglement
(endpoints qui freinent la v2 : part du temps total, p95, erreurs ; une ligne par goulot avec ses chiffres)
## Variations écartées (bruit)
## Recommandations
## Limites de cette analyse

Règles strictes :
- Utilise UNIQUEMENT des chiffres présents dans ANALYSE ou RÉSUMÉ, recopiés exactement. N'en calcule pas de nouveaux.
- Écris les durées avec l'unité « ms » et les variations avec « % ».
- Les causes sont des hypothèses : écris « cause probable ».
- Si le verdict est INCONCLUSIF, dis clairement dans la section Verdict que les mesures ne sont
  pas fiables et que le test doit être relancé avant toute décision de livraison.
- Réponds uniquement avec le Markdown du rapport.
