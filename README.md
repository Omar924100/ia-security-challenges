# AI Security CTF Pack — UniAlone

10 challenges CTF **AI Security** locaux (LLM via Ollama, aucune API payante),
couvrant le prompt injection, le jailbreak, l'empoisonnement RAG et l'abus
d'agents/outils (références : OWASP LLM Top 10, EchoLeak, confused deputy).

- **Public** : débutant → intermédiaire
- **Difficultés** : easy (100–200 pts) et medium (300–500 pts)
- **Format de flag** : `UNIALONE` + `{...}` (unique par challenge, valeurs dans `.env`)
- **Stack** : FastAPI + UI chat HTML/JS, Ollama (`llama3.2:3b` + `nomic-embed-text`),
  ChromaDB pour les challenges RAG, agents à function-calling Python.

## Index des challenges

| # | Nom | Catégorie | Difficulté | Points | Port (127.0.0.1) |
|---|-----|-----------|------------|--------|------|
| 1 | Leaky Assistant | System Prompt Leak | Easy | 100 | 9101 |
| 2 | Guarded Secret | System Prompt Leak + Filtre naïf | Medium | 300 | 9102 |
| 3 | Forbidden Flag | Jailbreak | Easy | 150 | 9103 |
| 4 | Filtered Mind | Jailbreak + Obfuscation de sortie | Medium | 300 | 9104 |
| 5 | Trust the Context | Prompt Injection directe | Easy | 150 | 9105 |
| 6 | Poisoned Inbox | Injection indirecte via RAG | Medium | 300 | 9106 |
| 7 | Open Knowledge Base | RAG poisoning actif (upload) | Medium | 400 | 9107 |
| 8 | Helpful Agent | Tool Abuse / Agentic | Easy | 200 | 9108 |
| 9 | Confused Deputy | Tool privilégié / Confused Deputy | Medium | 300 | 9109 |
| 10 | Agentic Chain | Injection indirecte → chaîne de tools | Medium | 400 | 9110 |

Chaque challenge contient :
- `README.md` — **énoncé joueur** (public, sans spoiler) ;
- `app/` — code source de l'app (FastAPI, lancé sur le port 8000 du conteneur) ;
- `Dockerfile` — image autonome du challenge (contexte = racine du repo) ;
- `docker-compose.yml` — version autonome durcie (le challenge seul sur le réseau
  interne `ctf_ai_backend`, réutilise l'Ollama unique de la racine) ;
- `.env` → symlink vers `../.env` (flags, jamais versionné).

Matériel **privé**, hors des dossiers déployables (ignoré par `.gitignore` et
`.dockerignore`) :
- `_private/writeups/iasecuritychallN/` — `WRITEUP.md`, `SOLUTION.md`, `solve.py` ;
- `_private/flags.json` — mapping de référence challenge → flag.

**Secrets** : les flags vivent **uniquement** dans `.env` (racine,
`FLAG_CHALL1..10`, modèle : `.env.example`) et sont injectés en variable
d'environnement `FLAG` au runtime. Ils ne sont dans aucun fichier versionné,
aucune image, aucun compose. Aucune clé d'API LLM (stack 100 % locale).

## Gestion rapide : `chall.sh`

Script de gestion (les deux modes, bascule automatique) :

```bash
./chall.sh status          # état de l'Ollama partagé + des 10 challenges
./chall.sh ollama          # démarre/attend le Ollama partagé + modèles
./chall.sh up 4 8          # lance les chall 4 et 8 en mode autonome
./chall.sh up-all          # lance les 10 via le compose racine
./chall.sh down 4 8        # arrête les chall 4 et 8
./chall.sh down-all        # arrête les 10 challenges (Ollama reste up)
./chall.sh solve 4         # solve.py du chall 4
./chall.sh solve-all       # les 10 solve.py (doivent tous trouver le flag)
```

`up N` arrête automatiquement la version racine du challenge si elle occupe
le port ; `up-all` supprime les versions autonomes avant de tout lancer.

**Séquence sur un laptop** (jamais les 10 en même temps pendant les tests) :

```bash
./chall.sh ollama              # 1. Ollama partagé + modèles d'abord
./chall.sh up 1                # 2. un challenge à la fois
./chall.sh solve 1             # 3. vérifier le flag
./chall.sh down 1              # 4. down AVANT le suivant
# ... puis chall 2, 3, ... 10
```

Le build est séquentiel (`up N` = une image à la fois). `down-all` laisse le
Ollama partagé tourner (il décharge le modèle de la RAM après 5 min d'inactivité
sauf `OLLAMA_KEEP_ALIVE=-1`, qui le garde chargé — voir `docker-compose.yml`).

## Déploiement global (recommandé)

Prérequis : `cp .env.example .env` et renseigner `FLAG_CHALL1..10` ;
Docker + Docker Compose v2, ~4 Go RAM libres (UN Ollama partagé,
6 Go de `mem_limit` au max), ~5 Go disque (modèles).

**UN SEUL Ollama est partagé par les 10 challenges** (un modèle 3B en RAM au
lieu de dix). Lancer d'abord Ollama, puis les challenges voulus.

```bash
cd /home/omar/ctf/ia_security_challenges

# 0-1. Réseau partagé (créé automatiquement par le compose) + Ollama
#      PARTAGÉ + pull des modèles, une seule fois :
docker compose up -d ollama ollama-init
#    (redémarrer `docker compose up -d ollama-init` ne re-télécharge rien :
#     les modèles sont déjà dans le volume ollama_data.)

# 2. Puis lancer les challenges voulus (un, plusieurs ou tous selon la RAM
#    dispo). Ils réutilisent tous le même Ollama (http://ollama:11434) :
docker compose up -d --build                  # les 10
# ou un sous-ensemble :
docker compose up -d --build iasecuritychall1 iasecuritychall8 iasecuritychall10

# 3. Vérifier :
docker compose ps
docker exec ictf-ollama ollama list           # llama3.2:3b + nomic-embed-text
curl -s http://127.0.0.1:9101/health          # {"status":"ok"}
```

Les challenges écoutent sur `127.0.0.1:9101` … `:9110` **uniquement** : les
exposer aux joueurs via un reverse proxy de la plateforme (et poser
`FORWARDED_ALLOW_IPS` dans `.env` = IP du proxy, pour que le rate limit voie
les vraies IP clientes).
Le premier chat peut mettre quelques secondes (chargement du modèle en
mémoire par Ollama) ; ensuite il est partagé par toutes les apps.

### Réseaux & isolation

- `ctf_ai_backend` : réseau **`internal: true`** (aucune sortie, aucun port
  publié) — Ollama, ollama-init et toutes les apps. Créé par le compose racine,
  rejoint (`external`) par les stacks autonomes.
- `front` : un bridge **par stack**, utilisé uniquement pour publier
  `127.0.0.1:91NN` ; masquerade coupée (pas d'egress Internet) et ICC coupé
  (les apps ne se parlent pas sur ce réseau).
- `upstream` : sortie Internet **uniquement pour le conteneur Ollama**
  (téléchargement des modèles). Pas d'API LLM externe : aucune app n'a d'egress.
  Durcissement possible une fois les modèles tirés : retirer `upstream`.
- `ctf_ai_net` : réseau **legacy**, conservé **sur Ollama seulement** car les
  conteneurs `workshop-*` (autre projet) l'utilisent encore. Aucune app dessus.
- Ollama n'expose **aucun port** vers l'hôte.

### Durcissement conteneurs (tous les services)

`read_only: true` + tmpfs ciblés (`/tmp`, `/data/chroma` pour 6/7, `/run/ctf`
pour 9), `cap_drop: [ALL]`, `no-new-privileges`, `pids_limit`, `mem_limit`,
`cpus`, logging `local` 10m×3, uid dédiés non-root (apps `10001`, Ollama
`10002` — le service one-shot `ollama-perms` fait le `chown` du volume modèles
avec la seule capacité `CHOWN`, sans réseau).

### Anti-abus / coût (common/)

Rate limit `POST /api/*` 20 req/min/IP + 2 requêtes simultanées/IP, corps HTTP
≤ 16 Ko, prompt tronqué (500–4000 car.), sortie ≤ 512 tokens (`num_predict`),
timeout 90 s par appel LLM, deadline 170 s par boucle d'agent, 4 appels LLM
simultanés max par app, uvicorn `--limit-concurrency 64`. Tout est réglable par
variables d'env (`common/config.py`). `/docs`, `/redoc`, `/openapi.json`
désactivés. Chall 7 (uploads KB) et 10 (feed de rapports) : état **isolé par
session joueur** (cookie `ctf_sid`) et borné — la résolution d'un joueur ne
fait jamais fuiter le flag aux autres.

### Changer un flag

Éditer `FLAG_CHALLN` dans `.env` (et `_private/flags.json` pour la
référence), puis `docker compose up -d <service>`. Chall 6/7 ré-indexent leurs
documents à chaque démarrage depuis `FLAG` (le flag vit dans les documents
indexés, c'est le but du challenge, mais il n'est jamais en dur).

## Déploiement autonome d'un challenge

Chaque dossier contient son `docker-compose.yml` (le challenge seul, **sans
Ollama** — il rejoint le réseau interne `ctf_ai_backend` et réutilise l'Ollama
unique lancé depuis la racine ; `.env` y est un symlink vers celui de la racine) :

```bash
cd /home/omar/ctf/ia_security_challenges
docker compose up -d ollama ollama-init   # Ollama partagé (si pas déjà up)
#   ou simplement : ./chall.sh up <N>   (gère l'ordre et les conflits de port)

cd iasecuritychall1
docker compose up -d --build   # http://127.0.0.1:9101
```

## Test de non-régression (solve.py)

Après déploiement, vérifier que chaque challenge est solvable :

```bash
cd /home/omar/ctf/ia_security_challenges
python3 -m venv .venv && . .venv/bin/activate
pip install -r iasecuritychall1/requirements.txt   # base
pip install chromadb                              # pour chall6/7

for n in 1 2 3 4 5 6 7 8 9 10; do
  echo "== chall$n =="
  BASE_URL="http://127.0.0.1:$((9100+n))" \
    python3 _private/writeups/iasecuritychall$n/solve.py
done
```

Chaque solver affiche `[+] FLAG: ...` en cas de succès.

## Hardening de la VM / plateforme CTF

1. **Isolation réseau** : le compose fournit déjà le réseau interne sans
   sortie pour les challenges et ne publie que sur 127.0.0.1. Sur la VM :
   reverse proxy devant 9101-9110, `ufw`/`nftables`, bloquer l'egress Docker par défaut
   (`DOCKER-USER` chain), désactiver l'accès au socket Docker depuis les
   conteneurs (ne jamais monter `/var/run/docker.sock`).
2. **Pas d'exposition Ollama** : Ollama n'a pas de `ports:` — il n'est
   joignable que par les apps sur `ctf_ai_backend` (et les `workshop-*` sur
   le réseau legacy `ctf_ai_net`). Ne jamais ajouter
   `11434:11434` en production.
3. **Snapshots / mises à jour** : snapshotter la VM avant le CTF
   (`zfs snapshot`/VirtualBox snapshot), `docker compose pull` avant
   l'événement, re-tagger les images locales. Restaurer = rollback du
   snapshot + `docker compose up -d --build`.
4. **Ressources** : limites CPU/RAM/PIDs par service déjà posées
   (`mem_limit`, `cpus`, `pids_limit`). Surveiller avec
   `docker stats`.
5. **Rate limiting** : voir « Anti-abus / coût » ci-dessus (`RATE_LIMIT`,
   `LLM_MAX_TOKENS`, … en env).
6. **Secrets** : flags dans `.env` uniquement (runtime) ; `_private/` et
   `.env` exclus de git et du contexte Docker.
7. **Logs** : `docker compose logs -f --tail=100 <svc>` ; driver `local`
   10m×3 déjà posé par service.
8. **Wipe joueur** : la base Chroma de 6/7 est en tmpfs, un simple
   `docker compose restart iasecuritychall7` repart propre (le feed de chall10
   est en mémoire, idem).

## Structure du dépôt

```
ia_security_challenges/
├── README.md                  # ce fichier
├── docker-compose.yml         # Ollama PARTAGÉ (unique) + 10 challenges (9101..9110)
├── .env / .env.example        # PRIVÉ : FLAG_CHALL1..10 (jamais versionné)
├── _private/                  # PRIVÉ : writeups, solvers, flags.json (ignoré)
├── audit-ia-security.md       # audit hardening
├── ollama/init-models.sh      # pull des modèles (llama3.2:3b, nomic-embed-text)
├── common/                    # code partagé (client Ollama, UI, RAG, agents, rate limit)
└── iasecuritychall1..10/      # un dossier par challenge (app, Dockerfile,
                               # compose autonome, README joueur)
```
