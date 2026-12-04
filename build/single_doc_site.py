#!/usr/bin/env python3
"""Turn an assembled site into the ONE-document page (after build/merge_services.py), in place:

    build/single_doc_site.py <site-dir>

* index.html: SOURCES = the merged document only (no service switcher). With one document Scalar routes /tag/...,
  /description/... (no document slug), so /<old service>/<rest> with no operation in it goes to /<rest>; operation
  URLs are mapped one by one by assets/confluence-tree-redirects.js. The web server must serve index.html for those.
* assets/scalar.standalone.js, patch "suffix keys" (build/suffix_keys_patch.py): a same-METHOD+path operation of
  another service is its own path item "<path>~<key>"; Scalar drops "~<key>" wherever a URL is shown or sent and the
  client honours path-level servers. Anchors asserted.
"""
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import suffix_keys_patch  # noqa: E402

DOC = ("ehealth", "eHealth API", "scalar-docs/ehealth.json")
OLD = ("medical-events", "general-mis", "ehealth-pis", "ehealth-trusted-pis")


def main(site):
    idx = os.path.join(site, "index.html")
    html = open(idx, encoding="utf-8").read()
    html, n = re.subn(r"const SOURCES = \[.*?\];",
                      f"const SOURCES = [\n        {{ slug: '{DOC[0]}', title: '{DOC[1]}', url: '{DOC[2]}' }},\n      ];", html, count=1, flags=re.S)
    if n != 1: sys.exit("SOURCES not found in index.html")
    if "old-service-prefix" not in html:
        shim = ("<!-- old-service-prefix: /<service>/<rest> -> /<rest> (operations: confluence-tree-redirects.js) -->\n"
                "    <script>(function(){var m=location.pathname.match(/^\\/(" + "|".join(OLD) + ")(\\/.*)?$/);"
                "if(m&&!/\\/tag\\/[^\\/]+\\/(GET|POST|PUT|PATCH|DELETE)\\//.test(m[2]||''))history.replaceState(null,'',(m[2]||'/')+location.search+location.hash);})();</script>\n    ")
        html = html.replace('<script src="/assets/confluence-tree-redirects.js">', shim + '<script src="/assets/confluence-tree-redirects.js">', 1)
    if "merged-table-css" not in html:
        # Scalar lays markdown tables out with equal fixed columns and breaks words anywhere: the Overview table's
        # Service / Version columns became one letter wide. Column width by content; wrap only at spaces.
        css = ("      /* merged-table-css */ .markdown table{table-layout:auto!important}"
               ".markdown th,.markdown td{word-break:normal!important;overflow-wrap:break-word!important}\n    </style>")
        html = html.replace("    </style>", css, 1)
    open(idx, "w", encoding="utf-8").write(html)

    bundle = os.path.join(site, "assets", "scalar.standalone.js")
    suffix_keys_patch.main(bundle)
    # /assets/ is cached long-term: the patched bundle needs its own URL version, or browsers keep the old patch
    h = hashlib.sha1(open(bundle, "rb").read()).hexdigest()[:8]
    html = open(idx, encoding="utf-8").read()
    html, n = re.subn(r'(/assets/scalar\.standalone\.js\?v=[^"]*?)(?:-p[0-9a-f]{8})?"', rf'\1-p{h}"', html, count=1)
    if n != 1: sys.exit("scalar.standalone.js?v= not found in index.html")
    open(idx, "w", encoding="utf-8").write(html)
    print("  single-document page: index.html SOURCES -> ehealth, bundle patched (suffix keys)")


if __name__ == "__main__":
    main(sys.argv[1])
