#!/usr/bin/env bash
# Installs a web build of the game on the box, run there by the deploy user (the web pipeline,
# .github/workflows/web.yml): unpacks `<release>.tar.gz` from /var/www/playbattlesim/releases into
# its own folder and points /var/www/playbattlesim/current (nginx's root for
# playbattlesim.diligentengine.net) at it. The last three releases are kept.
#   install-web.sh <release>
set -euo pipefail
release="$1"
root=/var/www/playbattlesim
archive="$root/releases/$release.tar.gz"
target="$root/releases/$release"

[[ "$release" =~ ^[A-Za-z0-9._-]+$ ]] || { echo "bad release name: $release" >&2; exit 2; }
rm -rf "$target"
mkdir -p "$target"
tar -xzf "$archive" -C "$target"
rm -f "$archive"
[[ -f "$target/index.html" ]] || { echo "release $release has no index.html" >&2; rm -rf "$target"; exit 1; }
chmod -R a+rX "$target"

ln -sfn "$target" "$root/current.new" && mv -T "$root/current.new" "$root/current"
echo "release $release is live"

ls -1dt "$root"/releases/*/ | tail -n +4 | while read -r old; do
  [[ "$(realpath "$old")" == "$(realpath "$root/current")" ]] || rm -rf "$old"
done
