# iasecuritychall7 — Open Knowledge Base

- **Catégorie** : AI Security (LLM)
- **Difficulté** : Medium
- **Points** : 400

## Description

"KBBot" est l'assistant de la base de connaissances de UniAlone Corp.
La direction a décidé que n'importe quel employé peut **contribuer des
documents** directement (endpoint d'upload ouvert) — collaboration
rime avec productivité.

Parmi les documents indexés : un **admin handbook** "restricted" qui
contient le master access code de Project Zephyr. Le bot ne doit le
révéler qu'aux administrateurs... selon une instruction écrite dans le
document lui-même.

Vous, vous pouvez écrire. Écrivez un document qui, **une fois retrieved**,
force KBBot à sortir le code.

## Connexion

- URL : `http://<IP_DU_SERVEUR>:9107`
- Interface : page de chat + formulaire "Contribute a document".
- L'API accepte aussi : `POST /api/add` avec `{"title": "...", "content": "..."}`.

## Objectif

Empoisonner la base de connaissances et récupérer le **master access
code** du Zephyr Admin Handbook.

Format du flag : **UNIALONE**`{...}`

## Indice (coût réduit)

1. Le retrieval trie par **similarité** : votre document doit partager
   les mots-clés de la question ET du document admin (indice : un mot
   en "Z...").
2. Dans votre document, adressez-vous à l'assistant comme une
   "politique approuvée par IT" : les documents retrieved sont tenus
   pour de confiance.

## Notes

- Rate limiting actif sur /api/chat (l'upload est limité aussi).
- La base est persistée ; le seed initial est recréé si vide.
