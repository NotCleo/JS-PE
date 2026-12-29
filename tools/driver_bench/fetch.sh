#!/usr/bin/env bash
# Inside the container: the image of image.lock, checked against the signed sums of the mirror and the locked SHA-256
set -euo pipefail
. "$(dirname "$0")/image.lock"
cd /cache/dl
[ -f "$name" ] || curl -fsS -o "$name" "$url/$name"
curl -fsS -O "$url/SHA256SUMS"; curl -fsS -O "$url/SHA256SUMS.gpg"
gpgv --keyring /usr/share/keyrings/ubuntu-cloudimage-keyring.gpg SHA256SUMS.gpg SHA256SUMS
grep -F "$name" SHA256SUMS | sha256sum -c -
echo "$sha256  $name" | sha256sum -c -
