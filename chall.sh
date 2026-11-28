#!/usr/bin/env bash
# Gestion des challenges IA : un seul Ollama partagé, mode racine (tout) ou
# autonome (challenge par challenge). Voir README.md.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NET=ctf_ai_backend   # internal: true, created by the root compose
ALL=(1 2 3 4 5 6 7 8 9 10)
INIT_CTN="ia_security_challenges-ollama-init-1"

usage() {
  cat >&2 <<EOF
Usage: ./chall.sh <commande> [args]

  status              état de l'Ollama partagé et des 10 challenges
  ollama              démarre/attend le Ollama partagé + pull des modèles
  up N [N...]         lance le(s) challenge(s) N en mode autonome
                      (arrête la version racine si elle occupe le port)
  up-all              lance les 10 challenges via le compose racine
  down N [N...]       arrête le(s) challenge(s) N (mode racine ou autonome)
  down-all            arrête les 10 challenges (le Ollama partagé reste up)
  solve N             exécute _private/writeups/iasecuritychallN/solve.py
  solve-all           exécute les 10 solve.py (doivent tous afficher FLAG)
EOF
}

die() { echo "[!] $*" >&2; exit 1; }

need_docker() { docker info >/dev/null 2>&1 || die "Docker indisponible"; }

valid_n() {
  case "$1" in
    ''|*[!0-9]*) die "N invalide: $1 (attendu 1..10)" ;;
  esac
  [ "$1" -ge 1 ] && [ "$1" -le 10 ] || die "N invalide: $1 (attendu 1..10)"
}

compose_root() { (cd "$ROOT" && docker compose "$@"); }
compose_chall() { local n="$1"; shift; (cd "$ROOT/iasecuritychall$n" && docker compose "$@"); }

ensure_env() {
  [ -f "$ROOT/.env" ] || die ".env absent : cp .env.example .env puis renseigner FLAG_CHALL1..10"
}

ensure_net() {
  # Networks (ctf_ai_backend internal, upstream, legacy ctf_ai_net) are
  # created by the root compose itself, with the right compose labels.
  docker network inspect "$NET" >/dev/null 2>&1 || compose_root up --no-start ollama >/dev/null
}

ollama_healthy() {
  [ "$(docker inspect -f '{{.State.Health.Status}}' ictf-ollama 2>/dev/null)" = "healthy" ]
}

init_done() {
  local st code
  st="$(docker inspect -f '{{.State.Status}}' "$INIT_CTN" 2>/dev/null || true)"
  code="$(docker inspect -f '{{.State.ExitCode}}' "$INIT_CTN" 2>/dev/null || echo 1)"
  [ "$st" = "exited" ] && [ "$code" = "0" ]
}

ensure_ollama() {
  need_docker
  ensure_env
  ensure_net
  # Idempotent: no-op when ictf-ollama already matches the compose file.
  compose_root up -d ollama >/dev/null 2>&1 || compose_root up -d ollama
  if ! ollama_healthy; then
    echo "[*] Démarrage du Ollama partagé (ictf-ollama)..."
    local i
    for i in $(seq 1 90); do ollama_healthy && break; sleep 2; done
    ollama_healthy || die "Ollama pas healthy après 3 min"
  fi
  if ! init_done; then
    echo "[*] ollama-init : pull des modèles (idempotent, peut prendre du temps au 1er lancement)..."
    compose_root up -d ollama-init >/dev/null
    local i st
    for i in $(seq 1 600); do init_done && break; sleep 2; done
    init_done || die "ollama-init non terminé après 20 min (voir: docker logs $INIT_CTN)"
  fi
  echo "[+] Ollama partagé prêt : ictf-ollama (http://ollama:11434)"
}

root_up() { [ -n "$(docker ps -q --filter "name=^ictf-chall$1$")" ]; }
sa_up()   { [ -n "$(docker ps -q --filter "name=^iasc$1-app$")" ]; }
root_exists() { [ -n "$(docker ps -aq --filter "name=^ictf-chall$1$")" ]; }
sa_exists()   { [ -n "$(docker ps -aq --filter "name=^iasc$1-app$")" ]; }

port_of() { echo $((9100 + $1)); }

stop_root_twin() {
  if root_up "$1"; then
    echo "[i] ictf-chall$1 (mode racine) tourne sur le port $(port_of "$1") -> arrêt"
    compose_root stop "iasecuritychall$1" >/dev/null 2>&1 || true
  fi
}

down_sa_twin() {
  if sa_exists "$1"; then
    echo "[i] iasc$1-app (mode autonome) existant -> suppression"
    compose_chall "$1" down --remove-orphans >/dev/null 2>&1 || true
  fi
}

health() {
  curl -s -m3 "http://127.0.0.1:$(port_of "$1")/health" 2>/dev/null | grep -q '"ok"'
}

wait_health() {
  local n="$1" i
  for i in $(seq 1 45); do health "$n" && return 0; sleep 2; done
  return 1
}

cmd_status() {
  need_docker
  if ollama_healthy; then
    echo "ollama     : healthy   ictf-ollama (partagé, http://ollama:11434)"
  else
    echo "ollama     : DOWN      -> ./chall.sh ollama"
  fi
  init_done && echo "ollama-init: OK (modèles tirés)" || echo "ollama-init: à relancer (./chall.sh ollama)"
  printf '%-7s %-10s %-6s %s\n' "chall" "mode" "port" "health"
  local n
  for n in "${ALL[@]}"; do
    local mode="ARRETE"
    root_up "$n" && mode="racine"
    sa_up "$n" && mode="autonome"
    local h="-"
    [ "$mode" != "ARRETE" ] && { health "$n" && h="ok" || h="pas pret"; }
    printf '%-7s %-10s %-6s %s\n' "$n" "$mode" "$(port_of "$n")" "$h"
  done
}

cmd_up() {
  [ $# -ge 1 ] || { usage; exit 1; }
  local n
  for n in "$@"; do valid_n "$n"; done
  ensure_ollama
  for n in "$@"; do
    if sa_up "$n"; then echo "[=] chall$n déjà up (autonome)"; continue; fi
    stop_root_twin "$n"
    echo "[*] chall$n -> up autonome (iasc$n-app)..."
    compose_chall "$n" up -d --build
    wait_health "$n" && echo "[+] chall$n : http://127.0.0.1:$(port_of "$n")" \
                    || echo "[!] chall$n : pas de /health après 90s (docker logs iasc$n-app)"
  done
}

cmd_up_all() {
  ensure_ollama
  local n
  for n in "${ALL[@]}"; do down_sa_twin "$n"; done
  echo "[*] up des 10 challenges (mode racine, build séquentiel)..."
  compose_root up -d --build
  local ok=0
  for n in "${ALL[@]}"; do wait_health "$n" && ok=$((ok+1)) || echo "[!] chall$n pas ready"; done
  echo "[+] $ok/10 challenges sur http://127.0.0.1:9101..9110"
}

cmd_down() {
  [ $# -ge 1 ] || { usage; exit 1; }
  local n
  for n in "$@"; do
    valid_n "$n"
    if sa_up "$n"; then
      echo "[*] chall$n (autonome) -> down"
      compose_chall "$n" down --remove-orphans >/dev/null
    elif root_up "$n" || root_exists "$n"; then
      echo "[*] chall$n (racine) -> stop"
      compose_root stop "iasecuritychall$n" >/dev/null 2>&1 || true
    else
      echo "[=] chall$n déjà arrêté"
    fi
  done
}

cmd_down_all() {
  need_docker
  local n
  for n in "${ALL[@]}"; do down_sa_twin "$n"; done
  echo "[*] arrêt des 10 challenges (mode racine) — le Ollama partagé reste up"
  compose_root stop iasecuritychall1 iasecuritychall2 iasecuritychall3 \
                 iasecuritychall4 iasecuritychall5 iasecuritychall6 \
                 iasecuritychall7 iasecuritychall8 iasecuritychall9 \
                 iasecuritychall10 >/dev/null 2>&1 || true
  echo "[+] fait"
}

run_solver() {
  local n="$1" py="$ROOT/.venv/bin/python"
  [ -x "$py" ] || py="python3"
  ( cd "$ROOT" && BASE_URL="http://127.0.0.1:$(port_of "$n")" "$py" "_private/writeups/iasecuritychall$n/solve.py" )
}

cmd_solve() {
  [ $# -ge 1 ] || { usage; exit 1; }
  local n rc=0
  for n in "$@"; do
    valid_n "$n"
    root_up "$n" || sa_up "$n" || die "chall$n n'est pas lancé (./chall.sh up $n ou up-all)"
    echo "== chall$n =="
    run_solver "$n" | tail -1 || rc=1
  done
  return $rc
}

cmd_solve_all() {
  local n rc=0 pass=0
  for n in "${ALL[@]}"; do
    if root_up "$n" || sa_up "$n"; then
      echo "== chall$n =="
      if run_solver "$n" | tail -1; then pass=$((pass+1)); else rc=1; fi
    else
      echo "== chall$n == SKIP (non lancé)"; rc=1
    fi
  done
  echo "[$pass/10 flags trouvés]"
  return $rc
}

case "${1:-}" in
  status)    shift; cmd_status "$@" ;;
  ollama)    shift; ensure_ollama "$@" ;;
  up)        shift; cmd_up "$@" ;;
  up-all)    shift; cmd_up_all "$@" ;;
  down)      shift; cmd_down "$@" ;;
  down-all)  shift; cmd_down_all "$@" ;;
  solve)     shift; cmd_solve "$@" ;;
  solve-all) shift; cmd_solve_all "$@" ;;
  *)         usage; [ $# -eq 0 ] && exit 1 ;;
esac
