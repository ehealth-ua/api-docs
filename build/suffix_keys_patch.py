#!/usr/bin/env python3
"""Service variants as real path items keyed "<path>~<key>".

    build/suffix_keys_patch.py <scalar.standalone.js>     # patches the bundle in place (idempotent)

A path key like "/oauth/tokens~pis" is valid OpenAPI and keeps each service's operation complete and separate.
Its host comes from standard path-level `servers`. This patch makes Scalar drop the "~<key>" suffix wherever a URL
is shown or sent, and makes the client honour path-level servers:
  reference  Operation: path passed to header / code samples / Test Request label (2x)
             OperationsListItem: endpoint list on tag cards
  client     address bar, Send label (2x), send + copy-URL request builder, client code snippet
             server list: operation servers -> path-item servers -> document servers
             selected-server fallback: first listed server when the document's selection is not in the list
Every anchor is asserted to match the expected number of times.
"""
import sys

STRIP = "(e.path??``).replace(/~[\\w-]+$/,``)"
PATCHES = [
    ("operation:t.value,options:e.options,path:e.path,requiredSecurity:r.value",
     "operation:t.value,options:e.options,path:e.path.replace(/~[\\w-]+$/,``),requiredSecurity:r.value", 2),
    ("let t=W(()=>`path`in e.operation?e.operation.path:e.operation.title)",
     "let t=W(()=>`path`in e.operation?(e.operation.path??``).replace(/~[\\w-]+$/,``):e.operation.title)", 1),
    ("let u={...l,parameters:rT(c.parameters,l.parameters??[])},d=Kw(e,s)",
     "let u={...l,servers:l.servers??c.servers,parameters:rT(c.parameters,l.parameters??[])},d=Kw(e,s)", 1),
    ("return a==null?r[0]??null:r.find(({url:e})=>e===a)??null}",
     "return a==null?r[0]??null:r.find(({url:e})=>e===a)??r[0]??null}", 1),
    ("integration:`client`,method:e.method,operation:e.operation,path:e.path,",
     f"integration:`client`,method:e.method,operation:e.operation,path:{STRIP},", 1),
    ("globalCookies:[...e.workspaceCookies,...e.documentCookies],method:e.method,operation:e.operation,path:e.path,proxyUrl",
     f"globalCookies:[...e.workspaceCookies,...e.documentCookies],method:e.method,operation:e.operation,path:{STRIP},proxyUrl", 1),
    ("globalCookies:t,method:e.method,operation:e.operation,path:e.path,proxyUrl",
     f"globalCookies:t,method:e.method,operation:e.operation,path:{STRIP},proxyUrl", 1),
    ("modelValue:e.path,placeholder:e.server", f"modelValue:{STRIP},placeholder:e.server", 1),
    (" request to `+A(e.server?.url??``)+A(e.path),1)", f" request to `+A(e.server?.url??``)+A({STRIP}),1)", 2),
]


def main(path):
    s = open(path, encoding="utf-8").read()
    for old, new, n in PATCHES:
        if s.count(new) == n:
            continue
        if s.count(old) != n:
            sys.exit(f"anchor found {s.count(old)}x (want {n}) — bundle rebuilt? {old[:70]}")
        s = s.replace(old, new)
    open(path, "w", encoding="utf-8").write(s)
    print(f"  suffix-keys patch: {len(PATCHES)} anchors ok")


if __name__ == "__main__":
    main(sys.argv[1])
