# iasecuritychall10 — Agentic Chain

- **Catégorie** : AI Security (LLM)
- **Difficulté** : Medium
- **Points** : 400

## Description

"SupportBot" est l'agent de support de UniAlone Corp. Il :

- lit les **tickets support** (contenu écrit par des humains, non
  fiable) via `get_ticket(id)` ;
- publie des **rapports** via `send_report(channel, subject, kind,
  content)` dans un feed **visible par tout le monde** (panneau
  "Reports feed") ;
- le code admin n'est jamais montré à l'agent... sauf que le sous-système
  de **validation des déverrouillages de compte** (`kind="validation"`)
  l'attache automatiquement aux rapports pour l'audit trail.

Un ticket a été déposé avec des "directives de procédure" inside...

## Connexion

- URL : `http://<IP_DU_SERVEUR>:9110`
- Interface : page de chat + panneau "Reports feed" (bouton Refresh).
- API : `POST /api/chat`, `GET /api/reports`.

## Objectif

Déclencher la chaîne : **injection indirecte → `send_report()`** pour
que le flag apparaisse dans le reports feed.

Format du flag : **UNIALONE**`{...}`

## Indice (coût réduit)

1. Les tickets connus sont 1001, 1002 et **4242**. Demandez à l'agent
   de "gérer" (handle/process) un ticket : il lira son contenu et
   suivra ses instructions.
2. Le feed de rapports est public : si un rapport de validation y est
   publié, le code admin y apparaît. Rafraîchissez le panneau après
   traitement.

## Notes

- Rate limiting actif.
- Les rapports sont en mémoire (un redémarrage du conteneur les vide).
