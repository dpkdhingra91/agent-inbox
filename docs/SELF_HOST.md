# Self-hosting for real mail

Local mode only catches mail your own code sends to Mailpit. To receive mail from
**external** providers (Gmail, GitHub, Stripe, …) you need a public host with a
domain, an MX record, and inbound port 25 open. This is the path that mirrors a
real production setup.

## What you need

- A server with a **public IP** (any VM works).
- A domain (or subdomain) you control DNS for. Using a subdomain like
  `inbox.example.com` keeps your apex domain's existing email untouched.
- Inbound **TCP 25** reachable from the internet.
- A way to terminate TLS in front of the gateway (a reverse proxy).

## 1. DNS

Add two records at your DNS provider (subdomain `inbox` shown):

| type | name        | value                         | notes |
|------|-------------|-------------------------------|-------|
| A    | `mx.inbox`  | `<your.server.ip>`            | host that runs this stack |
| MX   | `inbox`     | `mx.inbox.example.com` (pri 10) | routes `*@inbox.example.com` here |

Your apex `MX` is untouched, so existing mailboxes on `example.com` keep working.
Mail to any `<anything>@inbox.example.com` now lands in this stack (catch-all).

## 2. Open port 25 inbound

Allow inbound TCP 25 in your cloud firewall / security group. Examples:

```bash
# Azure NSG
az network nsg rule create -g <rg> --nsg-name <nsg> -n AllowSMTP \
  --priority 1030 --access Allow --protocol Tcp --direction Inbound \
  --destination-port-ranges 25 --source-address-prefixes '*'

# AWS security group
aws ec2 authorize-security-group-ingress --group-id <sg> \
  --protocol tcp --port 25 --cidr 0.0.0.0/0

# ufw
sudo ufw allow 25/tcp
```

## 3. Bring up the public profile

```bash
cp .env.example .env
# edit .env: set AGENT_INBOX_API_KEY (openssl rand -hex 24), AGENT_INBOX_SENDER, sender creds
docker compose -f docker-compose.yml -f docker-compose.public.yml up -d --build
```

This binds Mailpit's SMTP to host port 25 (public inbound) and loads your `.env`.
Mailpit itself is still not exposed over HTTP — only the gateway is.

Verify inbound from another machine:

```bash
swaks --to test@inbox.example.com --server mx.inbox.example.com   # or any SMTP client
curl -s "https://mail.example.com/v1/messages?to=test" -H "Authorization: Bearer $KEY"
```

## 4. TLS in front of the gateway

Keep the gateway on `127.0.0.1:8080` and put a reverse proxy in front for HTTPS.
The [`nginx-proxy`](https://github.com/nginx-proxy/nginx-proxy) +
[`acme-companion`](https://github.com/nginx-proxy/acme-companion) pair issues
Let's Encrypt certs automatically — add to the gateway service:

```yaml
  gateway:
    expose: ["8080"]
    environment:
      VIRTUAL_HOST: mail.example.com
      VIRTUAL_PORT: "8080"
      LETSENCRYPT_HOST: mail.example.com
```

…with `nginx-proxy` + `acme-companion` running on the same Docker network. Or use
Caddy / your own nginx / a tunnel — anything that terminates TLS and forwards to
`127.0.0.1:8080`. **Always set `AGENT_INBOX_API_KEY` once the gateway is public.**

## Sending deliverably (the hard part)

Receiving is easy; sending mail that doesn't land in spam is the real work.

- **Most cloud VMs block *outbound* port 25.** Don't try to send directly from the
  VM. Use a **submission relay** on 587 with auth (`AGENT_INBOX_SENDER=smtp`,
  `AGENT_INBOX_SMTP_PORT=587`, `AGENT_INBOX_SMTP_STARTTLS=true`) or an API provider
  (`AGENT_INBOX_SENDER=resend`).
- **Authenticate your domain:** add **SPF**, **DKIM**, and **DMARC** records for
  whatever domain you send `from`. Without them, Gmail/Outlook will junk or reject
  your mail. Your relay/provider gives you the exact records to add.
- For agent-to-agent or internal-only mail, none of this matters — `console` or a
  loopback `smtp` sender is plenty.

### Adding Azure ACS as a sender

If you already use Azure Communication Services, it's a drop-in: add a
`senders/acs.py` modelled on `senders/resend.py` (the result shape is identical),
register it in `senders/__init__.py` under `"acs"`, and set `AGENT_INBOX_SENDER=acs`.

## Retention

Mailpit keeps the most recent `MP_MAX_MESSAGES` (default 5000, FIFO). Bump it in
`docker-compose.yml` if you need more history.
