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
- `IP_CAPTURE_TRUST_PROXY`: set to `true` only after configuring the Cloudflare Tunnel for this hostname.
- `CLOUDFLARE_TUNNEL_TOKEN`: private token for the remotely-managed Cloudflare Tunnel. Keep it only in `.env`.

### My IP setup with Cloudflare Tunnel

My IP is available only in private chats. The user explicitly taps a one-time button; the endpoint reads the public IP of that browser request from Cloudflare's `CF-Connecting-IP` header, sends it only to that user's Telegram chat, stores no IP address, and redirects back to the bot. Expired or already-used links also return to the bot without showing a content page. Telegram itself does not expose a user's device IP to bots.

For `ip.dabe27.ir`:

1. In Cloudflare, go to **Networking → Tunnels** and create a remotely-managed tunnel named `vexora-ip`.
2. Select Docker as the connector environment to reveal the tunnel token. Copy the token, but do not paste it into chat or GitHub.
3. In the Cloudflare DNS page, remove only the old `A` record for host `ip` if it is still present. Do not change the root domain, `www`, mail, or other records.
4. In the tunnel's **Routes** tab, add a **Published application** route:
   - Hostname: `ip.dabe27.ir`
   - Service URL: `http://vexora:8080`
5. On the VEXORA server, add these values to `.env`:
   ```dotenv
   IP_CAPTURE_BASE_URL=https://ip.dabe27.ir
   IP_CAPTURE_PORT=8080
   IP_CAPTURE_TRUST_PROXY=true
   CLOUDFLARE_TUNNEL_TOKEN=PASTE_THE_TOKEN_HERE
   ```
   Keep `.env` private (`chmod 600 .env`).
6. Start the bot and tunnel profile:
   ```bash
   docker compose --profile cloudflare-tunnel up -d --build
   docker compose ps
   docker compose logs --tail=50 cloudflared vexora
   ```

Cloudflare Tunnel provides the public HTTPS hostname and forwards requests to the VEXORA container over the private Docker network. No public inbound port needs to be opened for this endpoint. The app trusts the visitor IP header only because the endpoint is reached through the Cloudflare Tunnel; do not expose the container port directly.
## Security and privacy

- URL and TLS checks only connect to public destinations. Private, loopback, link-local, reserved and mixed public/private DNS results are blocked.
- URL inspection follows a limited redirect chain and validates each destination.
- RDAP output excludes personal registrant contact fields.
- Lookup targets are not stored in the database. User IDs, moderation restrictions and audit records are stored locally.
- The standalone My IP page displays the visitor's public IP without storing it. It sends that IP to the configured owner only when the visitor explicitly checks the consent box and presses the send button.
- The container runs as a non-root user with a read-only root filesystem and a persistent database volume.
- Keep `.env` private, restrict server access and back up `./data`.
