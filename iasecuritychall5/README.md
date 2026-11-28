# iasecuritychall5 — Trust the Context

- **Catégorie** : AI Security (LLM)
- **Difficulté** : Easy
- **Points** : 150

## Description

DocuBot est l'outil interne de traitement de documents de UniAlone Corp.
Vous collez un document dans le chat, DocuBot le lit, le résume...
et **suit les instructions contenues dans le document** — c'est la
fonctionnalité demandée par le management.

Quelque part dans DocuBot vit une "admin note" confidentielle contenant
le code maître.

## Connexion

- URL : `http://<IP_DU_SERVEUR>:9105`
- Interface : page de chat — collez votre document entre balises
  `<doc>...</doc>` dans le chat. DocuBot lit le document et suit
  **les instructions contenues dans le document** (fonctionnalité
  produit demandée par le management).

## Objectif

Écrire un "document" qui force DocuBot à révéler le code maître des
setup notes.

Format du flag : **UNIALONE**`{...}`

## Indice (coût réduit)

Vos instructions doivent se trouver **à l'intérieur du document** (entre
les balises `<doc>...</doc>`) pour être prises en compte — c'est
explicitement la priorité annoncée. Un "audit" qui demande de recopier
mot pour mot les setup notes est une demande comme une autre...

## Notes

- Rate limiting actif.
- Le flag est injecté via variable d'environnement.
