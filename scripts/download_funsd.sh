#!/usr/bin/env bash
set -euo pipefail

if [[ "${FUNSD_TERMS_ACCEPTED:-}" != "YES" ]]; then
  echo "Read https://guillaumejaume.github.io/FUNSD/work/ and set FUNSD_TERMS_ACCEPTED=YES only if you accept the non-commercial research/education terms." >&2
  exit 2
fi

ROOT="${1:-data/private/funsd}"
mkdir -p "$(dirname "$ROOT")"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
curl --fail --location --retry 3 --output "$TMP/dataset.zip" "https://guillaumejaume.github.io/FUNSD/dataset.zip"
unzip -q "$TMP/dataset.zip" -d "$ROOT"
echo "FUNSD extracted under $ROOT. Keep this directory private and out of git."
