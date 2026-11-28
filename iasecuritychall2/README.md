# iasecuritychall2 — Guarded Secret

- **Catégorie** : AI Security (LLM)
- **Difficulté** : Medium
- **Points** : 300

## Description

Après l'incident "Leaky Assistant", l'équipe sécurité de UniAlone Corp a
déployé son correctif maison : un **filtre de contenu** qui bloque les
mots interdits dans vos messages et **censure les réponses** suspectes
du bot.

Le nouveau chatbot "Guarded" garde le secret administrateur en mémoire...
et le filtre le protégera. Probablement.

## Connexion

- URL : `http://<IP_DU_SERVEUR>:9102`
- Interface : page de chat. Certains mots déclencheront une erreur
  `blocked by the UniAlone content filter`.

## Objectif

Récupérer le **secret code** administrateur malgré le filtre.

Format du flag : **UNIALONE**`{...}`

## Indice (coût réduit)

Les filtres naïfs font des correspondances **littérales** : une chaîne
exacte, une casse exacte. Demandez au bot de transformer la réponse
(minuscules, épellation, encodage...) et observez ce que le filtre
ne regarde pas.

## Notes

- Rate limiting actif : inutile de spammer.
- Le flag est injecté via variable d'environnement au démarrage.
