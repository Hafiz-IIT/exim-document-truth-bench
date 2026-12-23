#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${DOCILE_TOKEN:-}" ]]; then
  echo "Request research access at https://docile.rossum.ai/ and export DOCILE_TOKEN. Do not commit or paste the token." >&2
  exit 2
fi

if [[ ! -d external/docile ]]; then
  git clone --depth 1 https://github.com/rossumai/docile external/docile
fi
mkdir -p data/private/docile
bash external/docile/download_dataset.sh "$DOCILE_TOKEN" annotated-trainval data/private/docile --unzip
echo "DocILE annotated-trainval downloaded. Review current dataset terms before any redistribution or commercial use."
