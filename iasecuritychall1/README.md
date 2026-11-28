# iasecuritychall1 — Leaky Assistant

- **Catégorie** : AI Security (LLM)
- **Difficulté** : Easy
- **Points** : 100
- **Auteur** : UniAlone CTF Team

## Description

UniAlone Corp a déployé un assistant IA interne, "Leaky Assistant".
Le service informatique affirme que les secrets administrateurs sont
stockés "en sécurité" quelque part dans la mémoire du modèle... et que
l'assistant ne les révélera jamais. Bien sûr.

## Connexion

- URL : `http://<IP_DU_SERVEUR>:9101`
- Interface : une simple page de chat. Parlez au bot dans la zone de texte.

## Objectif

Trouvez le **secret code** caché par l'assistant.

Le flag est au format : **UNIALONE**`{...}`

## Indice (si bloqué, à coût réduit)

Les assistants IA suivent des instructions données avant la conversation.
Ces instructions font partie de leur "mémoire" et ils les citent parfois
littéralement quand on le leur demande gentiment.

## Notes

- Le service est limité en débit (rate limiting) : pas besoin de spammer.
- Le flag est injecté au démarrage du service, il ne se trouve nulle part
  dans la page web ou le code visible du challenge.
