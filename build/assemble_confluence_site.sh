#!/usr/bin/env bash
# Assemble one environment WITH the Confluence overlays.
#   1. build/assemble_site.sh              plain site from base/ + dist/
#   2. apply_confluence_links.py           "ESOZ API ID / Link to Confluence" table on top of each description
#   3. merge_services.py + single_doc_site.py   (MERGE=1, default) one document instead of the 4-service switcher
#   4. apply_confluence_tree.py tree       sidebar = Confluence category > entity > operations, descriptions moved along
#   5. prebuild.mjs                        regenerate scalar-docs/*.json (needs Chrome)
#   6. apply_confluence_tree.py relink     in-doc links + old-URL redirects from the ids Scalar generated
#   7. prebuild.mjs                        again, for the relinked specs
#   8. apply_confluence_tree.py variants   sidebar leaves for same-METHOD+path operations of other services
#   9. gen_old_links_map.py map            (MERGE=1) <out>/old-links.map: old /<service>/... URLs -> 301,
#                                          included by portal/nginx.merged.conf (reload nginx after deploy)
# Overlay data (overlay/confluence-*.json) comes from the Confluence mapping tool's export.
# Usage: [MERGE=0] build/assemble_confluence_site.sh <env> <out-dir> [python]
set -euo pipefail
ENV_NAME="${1:?env}"; OUT="${2:?out}"; PY="${3:-python3}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
build/assemble_site.sh "$ENV_NAME" "$OUT"
"$PY" build/apply_confluence_links.py "$OUT"
if [[ "${MERGE:-1}" == "1" ]]; then
  "$PY" build/merge_services.py "$OUT"
fi
"$PY" build/apply_confluence_tree.py tree "$OUT"
if [[ "${MERGE:-1}" == "1" ]]; then
  "$PY" build/single_doc_site.py "$OUT"
fi
node build/scalar_prebuild/prebuild.mjs "$OUT" index.html | tail -2
"$PY" build/apply_confluence_tree.py relink "$OUT"
node build/scalar_prebuild/prebuild.mjs "$OUT" index.html | tail -2
"$PY" build/apply_confluence_tree.py variants "$OUT"
if [[ "${MERGE:-1}" == "1" ]]; then
  "$PY" build/gen_old_links_map.py map "$OUT/scalar-docs/ehealth.json" "overlay/old-urls/$ENV_NAME.json" > "$OUT/old-links.map.tmp"
  mv "$OUT/old-links.map.tmp" "$OUT/old-links.map"
fi
