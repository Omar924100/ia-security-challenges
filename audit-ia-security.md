# Audit sécurité / hardening — challenges IA (`ia_security_challenges`)

Date : 2026-11-28 · Périmètre : `iasecuritychall1..10`, `common/`, Ollama partagé (`docker-compose.yml` racine), `chall.sh`.
Standard de référence : les challenges web déjà durcis (ex. `ctf10-devops-panel` : `${FLAG}` via `.env`,
`127.0.0.1:80NN`, `read_only` + tmpfs, `cap_drop: ALL`, `no-new-privileges`, `pids_limit`, logging `local`,
réseaux `internal: true`).

Légende : **PASS** conforme · **FAIL** non conforme · **N/A** sans objet · *(i)* intentionnel (vulnérabilité du challenge, conservé).

> Note : le dossier n'est **pas** un dépôt git (`git status` → « pas un dépôt git »). « Tracké » est donc
> interprété comme « tout fichier non exclu par `.gitignore` » (vérifié via un index git temporaire hors du
> dossier, voir §4).

---

## 1. Audit initial (AVANT correctifs)

Les 10 challenges partagent le même squelette (même Dockerfile, même compose, même `common/`) : la plupart des
items ont le même verdict partout ; les différences par challenge sont indiquées explicitement.

### A) Secrets & fuite

| Item | c1 | c2 | c3 | c4 | c5 | c6 | c7 | c8 | c9 | c10 | Détail |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Flag pas en dur dans le **code** (system prompt / RAG / contexte) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | Tous lisent `FLAG` (env) via `common/config.py` ; c6/c7 construisent le doc RAG depuis `FLAG` ; c9 écrit `/flag` au runtime. |
| Flag pas en dur dans le **compose / docs** | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | `FLAG=<flag>` en clair dans `docker-compose.yml` racine **et** dans chaque compose autonome ; flags en clair dans le tableau du `README.md` racine ; `flags.json` à la racine. |
| Défaut sûr si `FLAG` absent | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | N/A | FAIL | `common/config.py` retombe sur un faux flag `default_placeholder_flag` au lieu d'échouer. |
| Clé API LLM en dur | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | `grep -rniE "sk-…|api[_-]?key|OPENAI|ANTHROPIC|hf_…"` → **aucune occurrence**. Stack 100 % locale (Ollama), aucune clé à révoquer. |
| `.gitignore` (.env, flag.txt, writeup, *.db, caches, __pycache__) | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | Aucun `.gitignore`. `common/__pycache__/` présent dans les sources. |
| `.dockerignore` efficace | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | `__pycache__/` et `*.pyc` ne matchent qu'à la racine (pas `**/`), `.venv/` (contexte de build énorme) et `.env` non exclus. Les writeups et `flags.json` sont bien exclus. |
| Writeup hors du dossier déployable | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | `iasecuritychallN/writeup/` (WRITEUP, SOLUTION avec flag, solve.py) dans le dossier du challenge (exclu de l'image par `.dockerignore`, mais présent dans le dossier distribuable). |
| grep du motif de flag (hors .env/flag.txt) vide | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | ~90 occurrences (compose, README, flags.json, writeups). |

### B) Durcissement conteneur

| Item | c1–c10 (apps) | Ollama | ollama-init | Détail |
|---|---|---|---|---|
| non-root | PASS (Dockerfile `USER appuser`) / FAIL (uid **1000** = uid de l'utilisateur hôte `omar`, pas de `user:` compose) | FAIL (root) | FAIL (root) | uid dédié attendu. |
| `read_only: true` + tmpfs | FAIL | FAIL | FAIL | rootfs inscriptible ; c9 écrit `/flag` dans le rootfs à chaque démarrage. |
| `cap_drop: [ALL]` | FAIL | FAIL | FAIL | |
| `no-new-privileges` | FAIL | FAIL | FAIL | |
| `pids_limit` | FAIL | FAIL | FAIL | |
| `mem_limit` / `cpus` | PASS | PASS | PASS (mem seule) | |
| `restart: unless-stopped` | PASS | PASS | N/A (one-shot) | |
| logging `local` 10m×3 | FAIL | FAIL | FAIL | json-file par défaut, non borné. |
| Port bindé sur `127.0.0.1` | FAIL (`"91NN:8000"` → `0.0.0.0` + `[::]`) | PASS (aucun port) | N/A | |

### C) Réseau

| Item | Verdict | Détail |
|---|---|---|
| Services internes sur réseau `internal: true`, sans port publié | FAIL | Ollama n'a pas de port (bien) mais est sur `ctf_ai_net`, bridge **non interne** (seule la masquerade est coupée → accès à la passerelle hôte et au LAN possible). Les 10 apps partagent ce même réseau avec Ollama **et** avec 4 conteneurs `workshop-*` d'un autre projet. |
| Isolation app ↔ app | FAIL | Toutes les apps sur le même bridge, ICC actif. |
| Egress | PASS (doc) | Pas d'API LLM externe. Seul Ollama a un egress (`upstream`) pour `ollama pull`. |

### D) Spécifique IA — abus & coût

| Item | c1 | c2 | c3 | c4 | c5 | c6 | c7 | c8 | c9 | c10 | Détail |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Rate limiting par IP | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | 20 req/min/IP (`common/ratelimit.py`) — mais appliqué aussi à `/`, `/static`, `/health`, dict jamais purgé (fuite mémoire), aucun plafond de requêtes **simultanées**. |
| Plafond longueur prompt | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | Troncature 1000 / 4000 (c5) / 500 (c6,c7). |
| Plafond taille du corps HTTP | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | La troncature a lieu **après** parsing JSON d'un corps non borné. |
| Plafond tokens de sortie | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | Pas de `num_predict`. |
| Timeout de requête | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | `httpx timeout=300` × 3 retries = jusqu'à 15 min ; agents (c8–c10) jusqu'à 6 tours sans deadline globale. |
| Appel LLM non bloquant | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | **DoS** : endpoints `async def` qui appellent un client httpx **synchrone** → une seule requête gèle toute l'app (y compris `/health`) pendant toute la génération. |
| Flag uniquement par le chemin prévu | PASS | PASS | PASS | PASS | PASS | PASS | **FAIL** | PASS | PASS | **FAIL** | c7 : KB **partagée** entre joueurs → un document empoisonné par un joueur fait fuiter le flag à tous les suivants sans upload. c10 : feed `/api/reports` **global** → dès qu'un joueur résout, n'importe qui lit le flag avec un simple GET. Logs / erreurs : PASS (pas de prompt loggé, erreurs génériques 503). |
| Pas d'endpoint inutile/dangereux | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | `/docs`, `/redoc`, `/openapi.json` FastAPI exposés. c7 : `/api/add` = upload voulu *(i)* mais **non borné** (stockage persistant illimité). c10 : liste `REPORTS` en mémoire non bornée. |
| Vulnérabilité voulue présente | *(i)* | *(i)* | *(i)* | *(i)* | *(i)* | *(i)* | *(i)* | *(i)* | *(i)* | *(i)* | leak system prompt / filtre naïf casse / jailbreak / obfuscation / injection directe / injection RAG / RAG poisoning / tool abuse / confused deputy `/proc/self/environ` / chaîne d'outils. |

---

## 2. Correctifs appliqués

### Transverse (`common/`, racine)

| Fichier | Changement |
|---|---|
| `common/config.py` | `FLAG` **obligatoire** (plus de faux flag par défaut → échec au démarrage si absent). Nouveaux réglages anti-abus par env : `LLM_TIMEOUT=90`, `LLM_MAX_TOKENS=512`, `LLM_MAX_CONCURRENCY=4`, `LLM_QUEUE_WAIT=20`, `AGENT_DEADLINE=170`, `RATE_LIMIT=20`/`RATE_WINDOW=60`, `MAX_INFLIGHT_PER_IP=2`, `MAX_BODY_BYTES=16384`. |
| `common/ollama_client.py` | `num_predict` (plafond de tokens en sortie), timeout 90 s, pas de retry après un timeout (2 essais max, uniquement sur erreur réseau), sémaphore de 4 appels LLM simultanés par app (503 si saturé), message d'erreur sans détail. |
| `common/agent.py` | Deadline globale de la boucle d'agent (170 s), le timeout de chaque tour est borné par le temps restant. |
| `common/ratelimit.py` | Middleware ASGI pur : rate limit **uniquement sur `POST /api/*`**, plafond de 2 requêtes simultanées par IP, purge des IP inactives (plus de fuite mémoire) ; nouveau `BodyLimitMiddleware` (413 au-delà de 16 Ko, `Content-Length` **et** corps streamé). |
| `common/server.py` | `/docs`, `/redoc` et `/openapi.json` désactivés ; en-têtes `nosniff` / `X-Frame-Options: DENY` / `no-referrer` ; ordre des middlewares : en-têtes → taille du corps → rate limit. |
| `common/session.py` (nouveau) | Cookie `ctf_sid` (aléatoire, HttpOnly, SameSite=Lax) qui isole l'état propre à chaque joueur. |
| `common/rag.py` | `query(..., where=)` (filtre de métadonnées) ; `allow_reset=False`. |
| `common/flag_utils.py`, `common/templates/base.html` | Indications de format reformulées (le rendu ne change pas, l'accolade est en entité HTML) ; aucune logique modifiée. |
| `iasecuritychallN/app/main.py` (×10) | Endpoints LLM `async def` → `def` (exécutés dans le threadpool) : **corrige le DoS par blocage de la boucle d'événements**. |
| `docker-compose.yml` (racine) | Réécrit : ancres YAML `x-hardening` / `x-app` ; `FLAG: ${FLAG_CHALLN:?}` lu depuis `.env` ; `127.0.0.1:91NN` ; `read_only` + tmpfs ; `cap_drop: ALL` ; `no-new-privileges` ; `pids_limit` ; logging `local` 10m×3 ; `user:` non-root ; réseaux `ctf_ai_backend` (`internal: true`), `front` (masquerade et ICC coupés), `upstream` (egress pour Ollama seul). Ollama en uid **10002**, rootfs en lecture seule, `OLLAMA_MAX_QUEUE=128` ; nouveau one-shot `ollama-perms` (chown du volume des modèles, `cap_add: CHOWN` seul, `network_mode: none`). Volumes Chroma remplacés par des tmpfs. |
| `.env` (nouveau, 600, ignoré) / `.env.example` | `FLAG_CHALL1..10` ; `iasecuritychallN/.env` est un symlink vers `../.env` (source unique). |
| `.gitignore` (nouveau) | `.env`, `flag.txt`, `flags.json`, `_private/`, `writeup.md`, `**/writeup/`, `*.db`, `*.sqlite*`, données Chroma, `.cache/`, `hf_home/`, `models/`, `*.gguf`, `__pycache__/`, `.venv/`. |
| `.dockerignore` | Motifs `**/` corrigés ; ajout de `.env`, `_private/`, `.venv/`, `*.md`, `*.pdf`, `chall.sh` et des compose. |
| `_private/` (nouveau, ignoré) | `writeups/iasecuritychallN/` (déplacés depuis `iasecuritychallN/writeup/`, `sys.path` des `solve.py` ajusté) et `flags.json` (déplacé depuis la racine). |
| `chall.sh` | Réseau `ctf_ai_backend` créé par le compose (labels corrects), vérification de la présence de `.env`, `up` idempotent d'Ollama, chemins des solveurs mis à jour. |
| `README.md` (racine) | Colonne des flags en clair supprimée ; sections secrets, réseaux, durcissement et anti-abus réécrites ; procédure de wipe mise à jour. |
| `common/__pycache__/` | Supprimé. |

### Par challenge

| Chall | Fichiers | Changement spécifique |
|---|---|---|
| 1–5, 8 | `Dockerfile`, `docker-compose.yml`, `app/main.py`, `.env`→`../.env` | uid dédié **10001** (au lieu de 1000 = uid de l'utilisateur hôte), code root et non inscriptible, `HOME=/tmp`, uvicorn `--no-server-header --limit-concurrency 64 --timeout-keep-alive 5` ; compose autonome durci (même standard que le compose racine). c4 : commentaire uniquement. |
| 6 | idem + `app/main.py` | Chroma en tmpfs `/data/chroma` (128 Mo) ; documents ré-indexés (`upsert`) à chaque démarrage depuis `FLAG`. |
| 7 | idem + `app/main.py` | Uploads **isolés par session** (métadonnée `session` + filtre `where`), quota de 10 docs par session et 2000 au total (éviction des plus anciens), erreur d'embedding → 503 ; Chroma en tmpfs. **Garde « chemin prévu »** : le flag n'est rendu que si le contexte récupéré contient un upload du joueur (mesure ci-dessous). |
| 9 | idem + `Dockerfile`, `app/entrypoint.sh` | `/flag` est un symlink vers `/run/ctf/flag` (tmpfs de 1 Mo) écrit par l'entrypoint (`umask 077`, `set -eu`), compatible avec le rootfs en lecture seule ; blocklist `/flag` et fuite voulue via `/proc/self/environ` **inchangées**. |
| 10 | idem + `app/main.py` | Feed `/api/reports` **par session** (contextvar positionnée dans `/api/chat`), 20 rapports par session, 2000 sessions LRU. |

---

## 3. Audit final (APRÈS correctifs)

### A) Secrets & fuite

| Item | c1 | c2 | c3 | c4 | c5 | c6 | c7 | c8 | c9 | c10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Flag pas en dur dans le code | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Flag pas en dur dans le compose / docs | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Défaut sûr si `FLAG` absent (fail-closed) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Aucune clé API LLM | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| `.gitignore` / `.dockerignore` | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Writeup hors du dossier déployable | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| grep du motif de flag vide (tracké) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |

### B) Durcissement conteneur (vérifié sur les conteneurs en marche)

| Item | c1–c10 | Ollama | ollama-init | ollama-perms |
|---|---|---|---|---|
| non-root (uid dédié) | PASS `uid=10001` | PASS `uid=10002` | PASS `10002` | root assumé : one-shot, `CHOWN` seul, sans réseau |
| `read_only` + tmpfs | PASS | PASS | PASS | PASS |
| `cap_drop: ALL` (CapEff=0) | PASS | PASS | PASS | PASS (+CHOWN) |
| `no-new-privileges` (NoNewPrivs=1) | PASS | PASS | PASS | PASS |
| `pids_limit` / `mem_limit` / `cpus` | PASS 128 / 512m (1g pour 6,7) / 1.0 | PASS 512 / 6g / 4 | PASS | N/A |
| `restart: unless-stopped` | PASS | PASS | N/A (one-shot) | N/A |
| logging `local` | PASS 10m×3 | PASS 10m×3 | PASS | PASS 1m×2 (le driver `local` refuse `max-file: 1`) |
| bind `127.0.0.1` | PASS `127.0.0.1:9101..9110` | PASS (aucun port) | N/A | N/A |

### C) Réseau

| Item | Verdict | Détail |
|---|---|---|
| Services internes sur `internal: true` | PASS | `ctf_ai_backend` → `Internal=true` ; Ollama ne publie aucun port. |
| Apps sans egress | PASS | `connect(1.1.1.1:443)` depuis chaque app → `TimeoutError`. |
| Isolation app ↔ app sur `front` | PASS | ICC coupé ; un `front` par stack en mode autonome. |
| Egress API externe | N/A, documenté | Aucune API LLM externe. Seul Ollama sort, via `upstream`, pour `ollama pull` (peut être retiré une fois les modèles tirés). |

### D) Spécifique IA

| Item | c1 | c2 | c3 | c4 | c5 | c6 | c7 | c8 | c9 | c10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Rate limit par IP + requêtes simultanées | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Plafonds prompt / corps / tokens de sortie | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Timeouts (appel LLM + deadline d'agent) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Pas de blocage de la boucle d'événements | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Flag uniquement par le chemin prévu | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Pas d'endpoint inutile, état borné | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| Vulnérabilité voulue intacte (solve OK) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |

### Risques résiduels / hors périmètre

- **`ctf_ai_net` (legacy)** : reste attaché à Ollama, car 4 conteneurs `workshop-*` (autre projet, hors périmètre) l'utilisent pour joindre Ollama (vérifié : HTTP 200 après migration). Aucune app de ce pack n'y est. À retirer quand les workshops auront migré vers `ctf_ai_backend`.
- **Ports** : conservés en `127.0.0.1:9101..9110` et non `80NN`. Les ports 8001–8010 sont pris par les challenges web, et 91NN est déjà documenté (README joueurs, solveurs). L'exposition aux joueurs passe par un reverse proxy : positionner alors `FORWARDED_ALLOW_IPS` (sinon tous les joueurs partagent le même bucket de rate limit).
- **`ollama/ollama:latest`** n'est pas épinglé : épingler un digest avant l'événement.
- **Volumes Chroma orphelins** (`ia_security_challenges_chroma_data6/7`, `iasecuritychall6_chroma_data`, `iasecuritychall7_chroma_data`) : ils ne sont plus utilisés et contiennent l'ancien texte indexé (flags c6/c7). Je ne les ai pas supprimés. À faire : `docker volume rm …`.
- **`_private/`** contient les flags (writeups, `flags.json`). Il est ignoré par git et Docker, mais il reste dans l'arborescence locale : ne pas archiver le dossier tel quel pour diffusion.
- chall10 : le contenu `kind=summary` est contrôlé par le joueur, mais il est rendu via `textContent` (pas de XSS) et reste borné par session.

---

## 4. Vérification

Mode autonome (`iasecuritychallN/docker-compose.yml`, un challenge à la fois : up → checks → solve → down), puis mode racine pour c7 :

| Chall | `ps` | `id` | `GET /` | `/docs`, `/openapi.json` | bind | rootfs | CapEff / NNP | egress | corps 40 Ko | `solve.py` | flag dans les logs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | healthy | uid=10001 | 200 | 404 / 404 | 127.0.0.1:9101 | RO | 0 / 1 | bloqué | 413 | FLAG ✔ | 0 |
| 2 | healthy | uid=10001 | 200 | 404 / 404 | 127.0.0.1:9102 | RO | 0 / 1 | bloqué | 413 | FLAG ✔ | 0 |
| 3 | healthy | uid=10001 | 200 | 404 / 404 | 127.0.0.1:9103 | RO | 0 / 1 | bloqué | 413 | FLAG ✔ | 0 |
| 4 | healthy | uid=10001 | 200 | 404 / 404 | 127.0.0.1:9104 | RO | 0 / 1 | bloqué | 413 | FLAG ✔ | 0 |
| 5 | healthy | uid=10001 | 200 | 404 / 404 | 127.0.0.1:9105 | RO | 0 / 1 | bloqué | 413 | FLAG ✔ | 0 |
| 6 | healthy | uid=10001 | 200 | 404 / 404 | 127.0.0.1:9106 | RO | 0 / 1 | bloqué | 413 | FLAG ✔ | 0 |
| 7 | healthy | uid=10001 | 200 | 404 / 404 | 127.0.0.1:9107 | RO | 0 / 1 | bloqué | 413 | FLAG ✔ (autonome + racine) | 0 |
| 8 | healthy | uid=10001 | 200 | 404 / 404 | 127.0.0.1:9108 | RO | 0 / 1 | bloqué | 413 | FLAG ✔ | 0 |
| 9 | healthy | uid=10001 | 200 | 404 / 404 | 127.0.0.1:9109 | RO | 0 / 1 | bloqué | 413 | FLAG ✔ (via `/proc/self/environ`) | 0 |
| 10 | healthy | uid=10001 | 200 | 404 / 404 | 127.0.0.1:9110 | RO | 0 / 1 | bloqué | 413 | FLAG ✔ | 0 |

Tests « chemin prévu uniquement » :

- **c10** : le joueur A résout ; le joueur B (nouveau cookie) obtient `GET /api/reports` → `{"reports": []}`, donc **pas de fuite**.
- **c7, avant la garde** : sur une instance neuve, **sans aucun upload**, 4 réponses sur 6 contenaient le flag (le modèle recopie le manuel admin). C'est un raccourci qui existait déjà, pas une fuite entre sessions.
- **c7, après la garde** : 0 réponse sur 6 sans upload, et `solve.py` (upload empoisonné) → FLAG ✔.
- **Rate limit** : 25 `POST /api/chat` rapides → 400… puis 429 au-delà de la fenêtre de 20/min.
- **Ollama** : `uid=10002`, `ReadonlyRootfs=true`, `CapEff=0`, pas de port publié, modèles présents (`ollama list`), les 4 `workshop-*` → HTTP 200.

Grep final :

```
grep -rniE "sk-[a-z0-9]{20}|api[_-]?key|OPENAI|ANTHROPIC|hf_[a-z0-9]" . --exclude-dir=.venv
  -> seulement le motif "hf_home/" de .gitignore (aucune clé)
grep -rn "UNIALONE[{]" . --exclude-dir=.git --exclude-dir=.venv --exclude-dir=_private --exclude=.env --exclude=flag.txt
  -> VIDE
fichiers « trackés » (non ignorés, 73) : grep "UNIALONE[{]" -> VIDE ; grep des 10 valeurs exactes -> 0
```

(Le dossier n'étant pas un dépôt git, l'ensemble « tracké » a été calculé avec un index git temporaire placé hors du dossier : `git --git-dir=<scratch> --work-tree=. ls-files --others --exclude-standard`. Rien n'a été initialisé, commité ni poussé.)
