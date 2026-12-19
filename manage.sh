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
  printf "${CYAN}       VEXORA SERVER CONTROL CENTER${RESET}\n"
  printf "${CYAN}       Telegram Network Intelligence${RESET}\n\n"
}

require_compose() {
  docker compose version >/dev/null 2>&1 || {
    printf "${RED}Docker Compose is unavailable.${RESET}\n"
    exit 1
  }
}

while true; do
  banner
  printf "${YELLOW}MAIN MENU${RESET}\n"
  printf "  ${GREEN}1)${RESET} 📊 System status\n"
  printf "  ${GREEN}2)${RESET} 📜 Live bot logs\n"
  printf "  ${GREEN}3)${RESET} 🔄 Restart VEXORA\n"
  printf "  ${GREEN}4)${RESET} 🚀 Pull updates + rebuild\n"
  printf "  ${GREEN}5)${RESET} ⏹ Stop VEXORA\n"
  printf "  ${GREEN}6)${RESET} 🚪 Exit\n\n"
  read -r -p "Choose an option [1-6]: " choice
  require_compose
  case "${choice}" in
    1)
      printf "\n${CYAN}CONTAINER STATUS${RESET}\n"
      docker compose ps
      printf "\n${CYAN}DISK${RESET}\n"
      df -h .
      if command -v free >/dev/null 2>&1; then
        printf "\n${CYAN}MEMORY${RESET}\n"
        free -h
      fi
      read -r -p "Press Enter to continue..."
      ;;
    2)
      printf "${YELLOW}Showing live logs. Press Ctrl+C to return.${RESET}\n"
      docker compose logs -f --tail=100 vexora || true
      ;;
    3)
      docker compose restart vexora
      printf "${GREEN}VEXORA restarted.${RESET}\n"
      read -r -p "Press Enter to continue..."
      ;;
    4)
      git pull --ff-only
      docker compose up -d --build --remove-orphans
      printf "${GREEN}Update and rebuild finished.${RESET}\n"
      read -r -p "Press Enter to continue..."
      ;;
    5)
      docker compose stop vexora
      printf "${YELLOW}VEXORA stopped.${RESET}\n"
      read -r -p "Press Enter to continue..."
      ;;
    6)
      printf "${CYAN}Goodbye.${RESET}\n"
      exit 0
      ;;
    *)
      printf "${RED}Invalid selection.${RESET}\n"
      sleep 1
      ;;
  esac
done
