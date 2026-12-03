#!/usr/bin/env bash
# Download the 36 GH Archive hour files used in this project.
# Existing nonempty files are kept. Compare them with data/raw_manifest.csv.
set -euo pipefail
repo_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
raw_dir="$repo_dir/data/raw"
mkdir -p "$raw_dir"
download_hour() {
    local name="$1" destination="$raw_dir/$1"
    if [[ -s "$destination" ]]; then
        printf 'Keeping %s\n' "$name"
        return
    fi
    printf 'Downloading %s\n' "$name"
    curl --fail --location --retry 3 --silent --show-error \
        --output "$destination.part" "https://data.gharchive.org/$name"
    mv -- "$destination.part" "$destination"
}
for h in {0..23}; do download_hour "2026-03-31-$h.json.gz"; done
for h in {0..11}; do download_hour "2026-04-01-$h.json.gz"; done
printf 'Done. Compare file sizes and SHA-256 hashes with data/raw_manifest.csv.\n'
