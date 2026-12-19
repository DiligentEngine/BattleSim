# Deploying the battle server

The server runs on a DigitalOcean box (Ubuntu 24.04, 1 CPU, 512 MB) at `battlesim.diligentengine.net`.
Players connect to `wss://battlesim.diligentengine.net`: nginx ends TLS (Let's Encrypt) and hands the
WebSocket to the server on the box's own port 7420, which the firewall keeps closed from outside.
`diligentengine.net` and `www` serve a placeholder page from `/var/www/diligentengine`.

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
