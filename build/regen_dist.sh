#!/usr/bin/env bash
# Regenerate dist/<env>/ — the ONE merged document of the four vendor services — from base/, overlay/ and portal/.
# Run after ANY change to base/<service>/<env>.yaml, overlay/, portal/index.html or portal/assets/.
# Needs local Chrome, `npm ci` in build/scalar_prebuild/ (done here if missing) and Python with PyYAML (PY=...).
#
#   1. assemble_site.sh (RAW=1)        the four services: base/<service>/<env>.yaml + version from overlay/
#   2. apply_confluence_links.py       metadata table (ESOZ API ID -> Confluence, Scope, Auth, Accessibility)
#   3. merge_services.py               one document: <path>~pis / ~tpis variants, PIS./TRUSTED PIS. names,
#                                      PIS servers, Overview (overlay/overview.md)
#   4. apply_confluence_tree.py tree   sidebar = Confluence category > entity > methods; FAILS if a method is in no
#                                      entity -> place it in overlay/confluence-tree.json or overlay/manual-placement.json
#   5. prebuild, relink, prebuild, variants   Scalar JSON, in-page links / old-link redirects, variant titles
#
# Writes dist/<env>/{ehealth.yaml, ehealth.json, confluence-tree-redirects.js, manifest.json, inputs.sha256}.
# Usage: [PY=python3] build/regen_dist.sh [env ...]     (default: prod preprod stage demo)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PY="${PY:-python3}"
"$PY" -c "import yaml" 2>/dev/null || { echo "PyYAML missing for $PY (set PY=...)" >&2; exit 1; }

ENVS=("$@")
[[ ${#ENVS[@]} -gt 0 ]] || ENVS=(prod preprod stage demo)

[[ -d build/scalar_prebuild/node_modules ]] || (cd build/scalar_prebuild && npm ci --silent)

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

for env in "${ENVS[@]}"; do
  echo "== $env"
  site="$TMP/$env"
  RAW=1 build/assemble_site.sh "$env" "$site" >/dev/null
  # assemble rewrites index.html (favicon); the manifest must hash the repo's portal/index.html
  cp portal/index.html "$site/index.html"
  "$PY" build/apply_confluence_links.py "$site"
  "$PY" build/merge_services.py "$site"
  "$PY" build/apply_confluence_tree.py tree "$site"
  node build/scalar_prebuild/prebuild.mjs "$site" index.html | tail -1
  "$PY" build/apply_confluence_tree.py relink "$site"
  node build/scalar_prebuild/prebuild.mjs "$site" index.html | tail -1
  "$PY" build/apply_confluence_tree.py variants "$site"
  rm -f "$ROOT/dist/$env/"*.json "$ROOT/dist/$env/"*.yaml "$ROOT/dist/$env/"*.js "$ROOT/dist/$env/"*.sha256
  cp "$site/specs/ehealth.yaml" "$site/scalar-docs/ehealth.json" "$site/scalar-docs/manifest.json" \
     "$site/confluence-tree-redirects.js" "$ROOT/dist/$env/"
  python3 build/merged_inputs.py write "$env" > "$ROOT/dist/$env/inputs.sha256"
done

echo "Done. Verify: for e in prod preprod stage demo; do build/assemble_site.sh \$e /tmp/site-\$e; done"
