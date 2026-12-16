#!/usr/bin/env bash
# Assemble the publishable site for one environment and verify it is not stale.
#
# The repository layout (base/, dist/, portal/) differs from the layout the page
# expects when served (index.html loads scalar-docs/<service>.json). This script
# maps one to the other, so the published site is:
#
#   <out>/index.html
#   <out>/assets/...
#   <out>/specs/ehealth.yaml            <- dist/<env>/ehealth.yaml  (the merged document, built by build/regen_dist.sh)
#   <out>/scalar-docs/ehealth.json      <- dist/<env>/ehealth.json
#   <out>/confluence-tree-redirects.js  <- dist/<env>/  (old in-page links -> merged doc)
#   <out>/scalar-docs/manifest.json     <- dist/<env>/manifest.json
#   <out>/old-links.map                 <- portal/old-links/<env>.map (nginx 301s for old /<service>/... URLs)
#   <out>/favicon.svg, favicon.ico      <- portal/favicon.svg, portal/favicon.ico
#
# RAW=1 (used by build/regen_dist.sh) assembles the four vendor services instead, as the input of the merge:
#   <out>/specs/<service>.yaml          <- base/<service>/<env>.yaml + overlay/<service>/meta.yaml (version)
#
# It then runs prebuild.mjs --check, which fails when a generated document no
# longer matches its spec, the Scalar bundle or index.html (needs only Node, no
# npm install and no browser). Set SKIP_PREBUILD_CHECK=1 on machines without Node.
#
# Usage: build/assemble_site.sh <env> <out-dir>
#   <env>  prod | preprod | stage | demo
set -euo pipefail

ENV_NAME="${1:?usage: assemble_site.sh <env> <out-dir>}"
OUT="${2:?usage: assemble_site.sh <env> <out-dir>}"

case "$ENV_NAME" in
  prod|preprod|stage|demo) ;;
  *) echo "unknown environment: $ENV_NAME (expected prod|preprod|stage|demo)" >&2; exit 1 ;;
esac

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

[[ -f portal/index.html && -d portal/assets ]] || { echo "portal/ is incomplete" >&2; exit 1; }
[[ "${RAW:-}" == "1" || -d "dist/$ENV_NAME" ]] || { echo "dist/$ENV_NAME is missing" >&2; exit 1; }

rm -rf "$OUT"
mkdir -p "$OUT/specs" "$OUT/scalar-docs"
cp portal/index.html "$OUT/index.html"
cp -R portal/assets "$OUT/assets"

count=0
if [[ "${RAW:-}" == "1" ]]; then
  for dir in base/*/; do
    svc="$(basename "$dir")"
    spec="base/$svc/$ENV_NAME.yaml"
    [[ -f "$spec" ]] || { echo "missing $spec" >&2; exit 1; }
    # base + overlay: the version lives in overlay/<svc>/meta.yaml, not in base/
    python3 build/apply_overlay.py apply "$ENV_NAME" "$svc" "$spec" > "$OUT/specs/$svc.yaml"
    count=$((count + 1))
  done
  [[ "$count" -gt 0 ]] || { echo "no services found in base/" >&2; exit 1; }
else
  python3 build/merged_inputs.py check "$ENV_NAME"
  for f in "dist/$ENV_NAME/ehealth.yaml" "dist/$ENV_NAME/ehealth.json" "dist/$ENV_NAME/confluence-tree-redirects.js" "portal/old-links/$ENV_NAME.map"; do
    [[ -f "$f" ]] || { echo "missing $f" >&2; exit 1; }
  done
  cp "dist/$ENV_NAME/ehealth.yaml" "$OUT/specs/ehealth.yaml"
  cp "dist/$ENV_NAME/ehealth.json" "$OUT/scalar-docs/"
  cp "dist/$ENV_NAME/confluence-tree-redirects.js" "$OUT/"
  cp "portal/old-links/$ENV_NAME.map" "$OUT/old-links.map"
  count=1
fi

# Static, environment-less docs (static/<name>/{index.html,openapi.yaml}): published once, on PROD only, each under its own
# path /<name>/ (e.g. /man-templates-rendering/). They are not services of the main page, so they need no base/<env> files.
if [[ "$ENV_NAME" == "prod" && -d static ]]; then
  for d in static/*/; do
    cp -R "$d" "$OUT/$(basename "$d")"
    echo "  static: /$(basename "$d")/"
  done
fi

if [[ "${RAW:-}" != "1" ]]; then
  [[ -f "dist/$ENV_NAME/manifest.json" ]] || { echo "missing dist/$ENV_NAME/manifest.json" >&2; exit 1; }
  cp "dist/$ENV_NAME/manifest.json" "$OUT/scalar-docs/manifest.json"
fi

if [[ "${SKIP_PREBUILD_CHECK:-}" == "1" || "${RAW:-}" == "1" ]]; then
  echo "prebuild check skipped (SKIP_PREBUILD_CHECK=1); CI runs it on every PR"
else
  node build/scalar_prebuild/prebuild.mjs --check "$OUT"
fi
# Favicon: an SVG (sharp at any size) with an .ico fallback for older browsers.
# Added after the staleness check on purpose: index.html in the repo keeps its
# icon placeholder (so its hash, recorded in the manifests, does not change) and
# the published copy points at the files in portal/.
if [[ -f portal/favicon.svg && -f portal/favicon.ico ]]; then
  cp portal/favicon.svg portal/favicon.ico "$OUT/"
  python3 - "$OUT/index.html" <<'PYEOF'
import re, sys
path = sys.argv[1]
with open(path, encoding="utf-8") as fh:
    html = fh.read()
links = '<link rel="icon" href="/favicon.ico" sizes="32x32" />\n    <link rel="icon" href="/favicon.svg" type="image/svg+xml" />'
new, n = re.subn(r'<link rel="icon"[^>]*>', links, html, count=1)
if n != 1:
    sys.exit(f"no <link rel=\"icon\"> found in {path}")
with open(path, "w", encoding="utf-8") as fh:
    fh.write(new)
PYEOF
fi

echo "assembled $ENV_NAME: $count document(s) -> $OUT ($(du -sh "$OUT" | cut -f1))"
