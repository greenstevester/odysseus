# Proton Mail email accounts

Proton Mail is widely used in Europe and has no native IMAP/SMTP. You connect
through Proton Mail Bridge, which exposes your mailbox as a local IMAP/SMTP
server.

## Requirements

- A paid Proton plan (Mail Plus, Unlimited, Family, or Business) — Bridge does
  not work on free accounts.
- Proton Mail Bridge running and signed in.

Desktop: run the Bridge app. Headless/Docker: run Bridge as a container on the
same network as Odysseus (below).

## Bridge in a container

Bridge only accepts connections from `127.0.0.1`, so community images wrap it
with a `socat` proxy and expose IMAP/SMTP on the container network. Add a
service next to Odysseus in `docker-compose.override.yml`:

```yaml
services:
  protonmail-bridge:
    build:
      dockerfile_inline: |
        FROM shenxn/protonmail-bridge@sha256:<digest>   # pin to a digest
        # Bridge self-updates to a build that links libfido2.so.1, which the
        # base image may lack; install it or the bridge won't start.
        RUN apt-get update \
         && apt-get install -y --no-install-recommends libfido2-1 \
         && rm -rf /var/lib/apt/lists/*
    restart: unless-stopped
    volumes:
      - protonmail:/root   # persists login + cache
volumes:
  protonmail:
```

`shenxn/protonmail-bridge` is third-party but runs the official Bridge binary —
pin the digest.

If the bridge fails with `error while loading shared libraries: libfido2.so.1`,
the symptom is open IMAP/SMTP ports but an empty greeting. `libfido2-1` fixes
it. A later update may need another lib — `ldd` the updated binary in the volume
and add it.

## First-run login

Login is interactive (password + 2FA). Run it once, then start the daemon:

```bash
docker compose run --rm protonmail-bridge init
#   login   -> Proton email, password, 2FA
#   info    -> note the Username and Bridge password
#   exit
docker compose up -d protonmail-bridge
```

The login persists in the volume. One Bridge can hold several accounts (`login`
each; `info` lists all). Use the Bridge password from `info`, not your Proton
password.

## Account settings (provider: Custom)

| Field         | Value                          |
| ------------- | ------------------------------ |
| IMAP host     | `protonmail-bridge`            |
| IMAP port     | `143`                          |
| IMAP STARTTLS | on                             |
| SMTP host     | `protonmail-bridge`            |
| SMTP port     | `25`                           |
| SMTP security | STARTTLS                       |
| Username      | Proton address (from `info`)   |
| Password      | Bridge password (from `info`)  |

`info` shows `127.0.0.1:1143/1025` — that's Bridge's loopback view. From a
separate Odysseus container, use the service name and its network ports
(`143`/`25`); `127.0.0.1` makes Odysseus dial itself (`[Errno 111] Connection
refused`).

SMTP must be STARTTLS, not SSL (SSL gives `[SSL: WRONG_VERSION_NUMBER]`).
Odysseus accepts Bridge's self-signed cert on the STARTTLS path.
