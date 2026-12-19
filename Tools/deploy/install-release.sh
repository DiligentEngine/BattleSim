#!/usr/bin/env bash
# Installs a battle server release on the box, run there by the deploy user (the server pipeline,
# .github/workflows/server.yml): unpacks `<release>.tar.gz` from /opt/battlesim/releases into its
# own folder, points /opt/battlesim/current at it, restarts the service and checks it came up.
# If it does not, the previous release goes back in. The last five releases are kept.
#   install-release.sh <release>
set -euo pipefail
release="$1"
root=/opt/battlesim
archive="$root/releases/$release.tar.gz"
target="$root/releases/$release"

[[ "$release" =~ ^[A-Za-z0-9._-]+$ ]] || { echo "bad release name: $release" >&2; exit 2; }
rm -rf "$target"
mkdir -p "$target"
tar -xzf "$archive" -C "$target"
rm -f "$archive"
chmod +x "$target/BattleSim.Server"

previous="$(readlink "$root/current" || true)"
ln -sfn "$target" "$root/current.new" && mv -T "$root/current.new" "$root/current"
sudo -n /usr/bin/systemctl restart battlesim

# Up when the service stays active and the port answers a WebSocket handshake.
for _ in $(seq 1 20); do
  sleep 1
  if sudo -n /usr/bin/systemctl is-active battlesim >/dev/null \
     && printf 'GET / HTTP/1.1\r\nHost: localhost\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n' \
        | timeout 3 nc -q 1 127.0.0.1 7420 2>/dev/null | head -1 | grep -q ' 101 '; then
    echo "release $release is up"
    # Keep the five newest releases (and whatever is current).
    ls -1dt "$root"/releases/*/ | tail -n +6 | while read -r old; do
      [[ "$(realpath "$old")" == "$(realpath "$root/current")" ]] || rm -rf "$old"
    done
    exit 0
  fi
done

echo "release $release did not come up; its log:" >&2
sudo -n /usr/bin/journalctl -u battlesim -n 40 --no-pager >&2 || true
if [[ -n "$previous" && -d "$previous" ]]; then
  ln -sfn "$previous" "$root/current.new" && mv -T "$root/current.new" "$root/current"
  sudo -n /usr/bin/systemctl restart battlesim
  echo "rolled back to $(basename "$previous")" >&2
fi
exit 1
