#!/usr/bin/env bash
set -Eeuo pipefail

CYAN='\033[1;36m'
GREEN='\033[1;32m'
PURPLE='\033[1;35m'
YELLOW='\033[1;33m'
RED='\033[1;31m'
RESET='\033[0m'

banner() {
  clear || true
  printf "${PURPLE}"
  cat <<'ART'
 __   __ _____  __   ___  ____   __
 \ \ / /| ____| \ \ / / |  _ \ / /
  \ V / |  _|    \ V /  | |_) / /
   | |  | |___    | |   |  _ < / /___
   |_|  |_____|   |_|   |_| \_\_____/
ART
  printf "${CYAN}        NETWORK INTELLIGENCE BOT${RESET}\n"
  printf "${CYAN}        Secure • Fast • Telegram First${RESET}\n\n"
}

ok()   { printf "${GREEN}[ OK ]${RESET} %s\n" "$1"; }
info() { printf "${CYAN}[ .. ]${RESET} %s\n" "$1"; }
fail() { printf "${RED}[ERR ]${RESET} %s\n" "$1"; exit 1; }

banner
printf "${YELLOW}VEXORA installation wizard${RESET}\n"
printf "1) Check prerequisites\n2) Configure bot credentials\n3) Build and launch\n\n"

command -v docker >/dev/null 2>&1 || fail "Docker is not installed. Install Docker Engine and Compose plugin first."
docker compose version >/dev/null 2>&1 || fail "Docker Compose plugin is missing."
ok "Docker and Docker Compose detected."

if [[ ! -f .env ]]; then
  printf "\n${YELLOW}Telegram configuration${RESET}\n"
  read -r -s -p "Bot token from BotFather: " BOT_TOKEN
  printf "\\n"
  [[ -n "${BOT_TOKEN}" ]] || fail "Bot token cannot be empty."
  read -r -p "Owner Telegram numeric ID(s), comma-separated: " OWNER_IDS
  [[ -n "${OWNER_IDS}" ]] || fail "At least one owner ID is required."
  if ! [[ "${OWNER_IDS}" =~ ^[0-9]+(,[0-9]+)*$ ]]; then
    fail "OWNER_IDS must be numeric IDs separated by commas."
  fi
  umask 077
  cat > .env <<EOF
BOT_TOKEN=${BOT_TOKEN}
OWNER_IDS=${OWNER_IDS}
DB_PATH=/data/vexora.db
LOG_LEVEL=INFO
EOF
  ok "Private .env file created."
else
  ok "Existing .env detected; credentials were not overwritten."
fi

mkdir -p data
info "Building VEXORA container..."
docker compose up -d --build
ok "VEXORA container started."
printf "\n${GREEN}Installation complete.${RESET}\n"
printf "Useful commands:\n"
printf "  docker compose ps\n"
printf "  docker compose logs -f vexora\n"
printf "  docker compose restart vexora\n"
printf "\n${YELLOW}Keep .env private and back up ./data.${RESET}\n"
