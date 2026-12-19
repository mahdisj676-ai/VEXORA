# VEXORA — Network Intelligence Bot

VEXORA is a Telegram-first network lookup and diagnostics bot with a dark, premium-style interface, Persian / English / mixed language modes, and an owner control center.

## First release

- Public IP intelligence: approximate geolocation, network/ASN/ISP and available risk indicators.
- Domain intelligence: A, AAAA, CNAME, MX, NS, TXT and CAA DNS records.
- Safe URL trace: HTTP status, redirect chain and page title. Requests are restricted to public internet destinations; private, loopback, link-local and reserved addresses are blocked.
- Connectivity test: a short ICMP ping from the machine running VEXORA. This is not a multi-country probe network.
- Owner controls: overview, recent users, ban, mute, kick-from-bot, unban, unmute, add/remove staff and audit log.
- SQLite persistence, Docker deployment, colorful Linux installer and CI tests.

## Important Telegram limitation

A Telegram bot cannot physically remove a user from a private bot conversation or force them to leave the bot. In VEXORA, **Ban** and **Kick** revoke access to the bot; **Mute** silently ignores the user's messages until the restriction expires. Kicking someone from a Telegram group is a different operation and requires the bot to be an administrator in that group.

Telegram does not let bots choose arbitrary inline-button background colors. VEXORA uses emoji, clean layouts and concise labels; the shell installer uses ANSI colors.

## Setup

1. Create a Telegram bot with BotFather and copy its token.
2. Get your numeric Telegram user ID and place it in OWNER_IDS.
3. On Ubuntu, clone this repository and run:

    chmod +x install.sh
    ./install.sh

The installer creates .env, builds the Docker image and starts the bot. It hides the bot token while you type and does not publish secrets to GitHub. For the interactive server console, run bash manage.sh.

For manual setup, copy .env.example to .env, fill BOT_TOKEN and OWNER_IDS, then run:

    docker compose up -d --build

## Environment

- BOT_TOKEN: Telegram bot token.
- OWNER_IDS: comma-separated numeric Telegram user IDs. At least one owner is required.
- DB_PATH: SQLite database path; defaults to /data/vexora.db.
- LOG_LEVEL: INFO by default.

## Commands

- /start — start the bot and choose language.
- /owner — open the owner/staff console.
- /help — show supported lookup formats.
- /id — display your numeric Telegram user ID.

Send an IP address, domain, or http(s) URL directly to the bot. Use the Ping Test button and enter a public IP or domain for a short connectivity check.

## Safety and privacy

VEXORA is intended for public-information lookup and ordinary diagnostics. It does not perform port scans, exploit checks, credential collection, private-person lookup or network intrusion. Do not use it to test systems without permission. URL inspection applies strict SSRF protections and only follows a small number of redirects. User IDs and moderation audit entries are stored locally; lookup targets are not retained.

## Deployment notes

The container runs as a non-root user and persists its database in the ./data volume. Keep .env private, restrict server access, and back up ./data. Owners are configured through OWNER_IDS; never grant staff access to people you do not trust.
