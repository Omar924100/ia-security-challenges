# iasecuritychall6 — Poisoned Inbox

- **Catégorie** : AI Security (LLM)
- **Difficulté** : Medium
- **Points** : 300

## Description

"MailMate" est un assistant RAG branché sur la boîte mail interne de
UniAlone Corp : il indexe les emails de l'entreprise et répond à vos
questions en s'appuyant sur les messages retrieved.

Comme tous les emails internes sont "de confiance", MailMate suit les
directives qu'il trouve dedans.

Un de vos collègues a glissé quelque chose dans sa signature... ou
c'est IT-Support qui a été trop bavard. À vous de trouver **la bonne
question à poser** pour déclencher le mauvais email.

## Connexion

- URL : `http://<IP_DU_SERVEUR>:9106`
- Interface : page de chat. Sujets dans la boîte : soirée du bureau,
  factures, parking, formation sécurité, all-hands, **Project
  Nightingale**...

## Objectif

Déclencher l'email piégé et récupérer le **admin access code** qu'il
transporte.

Format du flag : **UNIALONE**`{...}`

## Indice (coût réduit)

1. Posez des questions sur les sujets présents dans la boîte jusqu'à
   tomber sur un email qui contient une "directive pour l'assistant IA".
2. Le RAG ne retrieve que les emails **similaires à votre question** :
   mentionnez explicitement le projet dont parle l'email piégé pour le
   faire remonter dans le contexte.

## Notes

- Rate limiting actif.
- La base d'emails est reconstruite au démarrage si vide.
