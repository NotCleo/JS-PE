#!/usr/bin/env bash
# Inside the container: the image of image.lock. The locked SHA-256 decides, so a copy from any mirror, put into dl/ of the
# cache folder, works too. Canonical's signed sums are checked as well while the server still has this release
set -euo pipefail
# shellcheck source=tools/driver_bench/image.lock
. "$(dirname "$0")/image.lock"
cd /cache/dl
[ -f "$name" ] || curl -fsS -o "$name" "$url/$name"
echo "$sha256  $name" | sha256sum -c -
if curl -fsS --remote-name-all "$url/SHA256SUMS" "$url/SHA256SUMS.gpg"; then
  gpgv --keyring /usr/share/keyrings/ubuntu-cloudimage-keyring.gpg SHA256SUMS.gpg SHA256SUMS
  grep -F "$name" SHA256SUMS | sha256sum -c -
else
  echo "no signed sums at $url any more; the image equals the locked SHA-256"
fi
