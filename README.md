# VEXORA — Network Intelligence Bot

VEXORA is a Telegram bot for public network information and safe service diagnostics. It has a persistent, categorized reply menu, Persian / English / mixed language modes, and an owner control center.

## Tools

### Lookup
- Public IP intelligence: approximate geolocation, network, ASN / ISP and provider-reported indicators.
- Domain DNS: A, AAAA, CNAME, MX, NS, TXT, CAA and SOA records.
- URL inspector: HTTP status, redirect chain, page title, response time and basic response metadata.
- Domain registration (RDAP): registry, dates, status and nameservers. Registrant contact details are intentionally excluded.

### Connectivity
- My IP: an explicit one-time public IP check from the user's current browser/network; result returns to the private bot chat and is not stored.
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
- `IP_CAPTURE_BASE_URL`: optional public HTTPS base URL for the consent-based My IP endpoint. Leave empty to disable it.
- `IP_CAPTURE_PORT`: container listener port for My IP; defaults to `8080`.
- `IP_CAPTURE_HOST_PORT`: localhost host port for the reverse proxy; defaults to `18080`.
- `IP_CAPTURE_TRUST_PROXY`: set to `true` only when a trusted reverse proxy overwrites `X-Real-IP`.

### My IP setup (optional)

My IP is available only in private chats. The user explicitly taps a one-time button; the endpoint reads the public IP of that browser request, sends it only to that user's Telegram chat, stores no IP address, and redirects back to the bot. Expired or already-used links also return to the bot without showing a content page. Telegram itself does not expose a user's device IP to bots.

For this feature, configure a DNS name such as `ip.your-domain.example` with a valid HTTPS certificate, then set `IP_CAPTURE_BASE_URL=https://ip.your-domain.example` and `IP_CAPTURE_TRUST_PROXY=true` in `.env`. Configure your HTTPS reverse proxy to forward the `/my-ip/` path to `http://127.0.0.1:18080` and overwrite the client address header:

```nginx
location /my-ip/ {
    proxy_pass http://127.0.0.1:18080;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-Proto https;
}
```

Do not expose host port 18080 publicly. It is bound to localhost so only the local reverse proxy can reach it. After changing `.env`, rebuild the container.

## Security and privacy

- URL and TLS checks only connect to public destinations. Private, loopback, link-local, reserved and mixed public/private DNS results are blocked.
- URL inspection follows a limited redirect chain and validates each destination.
- RDAP output excludes personal registrant contact fields.
- Lookup targets are not stored in the database. User IDs, moderation restrictions and audit records are stored locally.
- My IP requests use short-lived, one-time tokens. The detected public IP is sent only to the requesting user's private chat and is not stored by VEXORA.
- The container runs as a non-root user with a read-only root filesystem and a persistent database volume.
- Keep `.env` private, restrict server access and back up `./data`.
