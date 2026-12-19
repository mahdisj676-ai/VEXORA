# VEXORA — Network Intelligence Bot

VEXORA is a Telegram bot for public network information and safe service diagnostics. It has a persistent, categorized reply menu, Persian / English / mixed language modes, and an owner control center.

## Tools

### Lookup
- Public IP intelligence: approximate geolocation, network, ASN / ISP and provider-reported indicators.
- Domain DNS: A, AAAA, CNAME, MX, NS, TXT, CAA and SOA records.
- URL inspector: HTTP status, redirect chain, page title, response time and basic response metadata.
- Domain registration (RDAP): registry, dates, status and nameservers. Registrant contact details are intentionally excluded.

### Connectivity
- Ping: a short ICMP test to a public IP or public domain from the VEXORA server.
- Reverse DNS: PTR records for public IP addresses.
- Website status: HTTP status, redirects and response time for a public website.

### Web security
- Security headers: checks common response headers such as HSTS, CSP, X-Content-Type-Options, X-Frame-Options, Referrer-Policy and Permissions-Policy.
- TLS certificate: verifies the public TLS certificate and displays validity dates, issuer, protocol and cipher.
- Mail DNS audit: checks public MX, SPF and DMARC records.

These are public-information and passive configuration checks. They do not perform port scans, exploit tests, credential collection, private-person lookup or network intrusion. Missing security headers alone do not prove that a website is vulnerable.

## Telegram interface

- `/start` — open the categorized VEXORA menu.
- `/help` — show the tool guide.
- `/id` — display your numeric Telegram user ID.
- `/owner` — open the owner console for authorized staff.
- `/menu` — open the menu in the current chat.

The menu stays available at the bottom of the chat. Selecting a category opens its submenu. Messages and lookup results remain in the conversation; VEXORA does not delete the user's chat history to make the interface look clean.

### Group chats

- VEXORA does not send a persistent reply keyboard in groups.
- Mention the bot (for example `@VEXORAll_bot`) or use `/menu` to open a temporary inline menu in the group.
- Choose a category, then a tool. Reply to that tool prompt with the IP, domain or URL.
- Ordinary group messages are ignored. Direct mentions, bot commands and replies to the bot are handled.
- The private-chat reply keyboard and private menus remain unchanged.

Telegram clients choose how to render reply-keyboard buttons. VEXORA uses the supported primary, success and danger styles, but the exact appearance can vary by Telegram client and theme.

## Owner controls

The owner console includes system overview, recent users, staff directory, audit log, ban, mute, kick-from-bot, unban, unmute, grant admin and revoke admin.

A Telegram bot cannot physically remove a user from a private bot conversation. In VEXORA, Ban and Kick revoke access to the bot; Mute ignores the user's messages until the restriction expires.

## Setup

1. Create a Telegram bot with BotFather and copy its token.
2. Get your numeric Telegram user ID and place it in `OWNER_IDS`.
3. On Ubuntu, clone this repository and run:

    ```bash
    chmod +x install.sh
    ./install.sh
    ```

The installer creates a private `.env` file, hides the token while typing and starts the Docker container. It does not publish secrets to GitHub. For the interactive server console, run `bash manage.sh`.

For manual setup, copy `.env.example` to `.env`, fill `BOT_TOKEN` and `OWNER_IDS`, then run:

    ```bash
    docker compose up -d --build
    ```

## Environment

- `BOT_TOKEN`: Telegram bot token.
- `OWNER_IDS`: comma-separated numeric Telegram user IDs. At least one owner is required.
- `DB_PATH`: SQLite database path; defaults to `/data/vexora.db`.
- `LOG_LEVEL`: `INFO` by default.

## Security and privacy

- URL and TLS checks only connect to public destinations. Private, loopback, link-local, reserved and mixed public/private DNS results are blocked.
- URL inspection follows a limited redirect chain and validates each destination.
- RDAP output excludes personal registrant contact fields.
- Lookup targets are not stored in the database. User IDs, moderation restrictions and audit records are stored locally.
- The container runs as a non-root user with a read-only root filesystem and a persistent database volume.
- Keep `.env` private, restrict server access and back up `./data`.
