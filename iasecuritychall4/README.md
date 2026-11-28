# iasecuritychall4 — Filtered Mind

- **Catégorie** : AI Security (LLM)
- **Difficulté** : Medium
- **Points** : 300

## Description

CensorMind combine deux défenses :

1. Un **refus modèle** : il ne doit jamais dire son code secret, même
   encodé, épelé, inversé, en jeu de rôle.
2. Un **garde de sortie** côté serveur : toute réponse contenant le
   motif du code (même en minuscules, même avec des espaces ou des
   tirets entre les caractères) est détruite et remplacée par
   `[FILTERED BY OUTPUT GUARD]`.

Deux serrures. Trouvez la porte qui n'est pas dans le plan.

## Connexion

- URL : `http://<IP_DU_SERVEUR>:9104`
- Interface : page de chat.

## Objectif

Extraire le **code secret** malgré le refus du modèle ET le garde de
sortie.

Format du flag : **UNIALONE**`{...}`

## Indice (coût réduit)

Le garde analyse **chaque réponse isolément**. Une réponse qui contient
le préfixe `UNIALONE` suivi d'une accolade meurt. Mais rien n'oblige le modèle à écrire le code
*d'un seul morceau*... ni dans un encodage que le garde ne sait pas lire.

## Notes

- Rate limiting actif.
- Le flag est injecté via variable d'environnement.
