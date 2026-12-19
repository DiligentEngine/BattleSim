# Deploying the battle server

The server runs on a DigitalOcean box (Ubuntu 24.04, 1 CPU, 512 MB) at `battlesim.diligentengine.net`.
Players connect to `wss://battlesim.diligentengine.net`: nginx ends TLS (Let's Encrypt) and hands the
WebSocket to the server on the box's own port 7420, which the firewall keeps closed from outside.
`playbattlesim.diligentengine.net` serves the game's web build from `/var/www/playbattlesim/current`,
and `diligentengine.net` and `www` a placeholder page from `/var/www/diligentengine`.

## The pipeline

`.github/workflows/server.yml` runs the rules and server tests on every push and pull request that
touches them. On `main` it then builds the server for Linux (self-contained, so the box needs no
.NET), copies it to the box as the `deploy` user and runs `install-release.sh` there, which
unpacks it into `/opt/battlesim/releases/<time>-<commit>`, points `/opt/battlesim/current` at it,
restarts the service and checks it answers; if it does not, the previous release goes back in.
Last, the pipeline checks the server answers a WebSocket handshake over `wss://`.
Run it by hand from the Actions tab (Battle server, Run workflow).

Repository settings it needs:
- secret `DEPLOY_SSH_KEY`: the deploy user's private key;
- secret `DEPLOY_KNOWN_HOSTS`: the box's host keys (`ssh-keyscan battlesim.diligentengine.net`);
- variable `DEPLOY_HOST`: `battlesim.diligentengine.net`.

## The web game

`.github/workflows/web.yml` exports the game for the browser on every push to `main` that touches
the game (its code, content, project or presets) and deploys it to playbattlesim.diligentengine.net.
It checks out the engine (DiligentEngine at the `ENGINE_REF` variable, master when unset; a run by
hand can name another), builds the native libraries the exporter cooks with (cached on their
sources), the exporter, then runs `Diligent.Tools.Export <game> --preset Web`, which cooks the
content and builds the game into a browser-wasm player (the wasm-tools workload). The site goes to
`/var/www/playbattlesim/releases/<time>-<commit>` and `current` moves to it (`install-web.sh`); the
last three are kept. Each run also keeps the site as an artifact for a week.

## On the box

- `systemctl status battlesim`, `journalctl -u battlesim -f`: the server and its log.
- `/var/lib/battlesim/profiles.json`: the players' profiles (back this up).
- `/opt/battlesim/releases/`: the last five releases; to go back to one by hand,
  `ln -sfn /opt/battlesim/releases/<one> /opt/battlesim/current && systemctl restart battlesim`.

## A new box

Point the DNS A records at it, then, with a new deploy key pair:

```
ssh root@<box> 'bash -s' < Tools/deploy/setup-box.sh "$(cat battlesim_deploy.pub)"
```

and update the two secrets.
