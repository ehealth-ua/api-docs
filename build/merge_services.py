#!/usr/bin/env python3
"""Merge the 4 service specs of an assembled site into ONE document (no multi-document switcher).

    build/merge_services.py <site-dir>        specs/{general-mis,medical-events,ehealth-pis,ehealth-trusted-pis}.yaml
                                              -> specs/ehealth.yaml (the four inputs are removed from the site)

* Every operation keeps its real path and records where it came from: `x-esoz-service: <service>`.
* The same METHOD + path in several services (14 on prod: auth, uaddresses, dictionaries, events) cannot be two
  operations in one OpenAPI document. Confluence documents them as separate pages, so they stay separate: the first
  service in SERVICES owns the operation, every other one becomes its OWN path item with a suffixed key:
      /oauth/tokens~pis:  {post: <whole PIS operation>, servers?: [...], parameters?: [...]}
  variant key = short service name (pis, tpis, ...). Valid OpenAPI; each service's operation stays complete. The Scalar
  fork (SCALAR_PATCHES.md, P13) drops "~<key>" wherever a URL is shown or sent, so the call is the real path, and
  reads operation- and path-level `servers`.
* Every operation of a service listed in overlay/service-servers.json gets that service's host for this environment
  as operation-level `servers`: eHealth PIS and Trusted PIS -> pis[-env] (API), PIS sign-in / sign-up pages -> pis-auth[-env].
* components.schemas with the same name and different content (Response_OK, Response_Error, …) are renamed for every
  service but the first that has them: <Name>__<key>, with all $refs of that service rewritten. Identical ones are shared.
* Every operation of a service in SUMMARY_PREFIX gets that prefix in its summary ("PIS. Get events list"), if it
  does not have it yet — new operations included, on every build.
* Tags with the same name and different descriptions get " (<Service title>)" appended for the later services.
* info.description: overlay/overview.md (one "Overview" section; {{version:<service>}} = that service's info.version,
  {{environment}} = "Environment: X" from the service descriptions). Without the template: one "## <Service title>"
  section per service (its own headings demoted one level).
"""
import copy
import json
import os
import re
import sys

import yaml

Loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
from yaml_io import Dumper  # quotes number-like strings (YAML 1.2 readers)
METHODS = ("get", "post", "put", "patch", "delete", "head", "options")
# order = precedence when a METHOD + path exists in several services
SERVICES = [("general-mis", "mis", "General MIS"), ("medical-events", "me", "Medical Events"),
            ("ehealth-pis", "pis", "eHealth PIS"), ("ehealth-trusted-pis", "tpis", "eHealth Trusted PIS")]
OUT = "ehealth"
SUMMARY_PREFIX = {"ehealth-pis": "PIS", "ehealth-trusted-pis": "TRUSTED PIS"}
SERVICE_SERVERS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "overlay", "service-servers.json")


OVERVIEW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "overlay", "overview.md")


def overview(versions, env, own, doc_server):
    """overlay/overview.md with versions and environment filled in; None if there is no template."""
    if not os.path.exists(OVERVIEW):
        return None
    t = re.sub(r"(?s)^<!--.*?-->\s*", "", open(OVERVIEW, encoding="utf-8").read())
    t = re.sub(r"\{\{version:([\w-]+)\}\}", lambda m: versions.get(m[1], "").replace(" ", "\u00a0"), t)
    t = t.replace("{{environment}}", (env or "").upper())
    t = re.sub(r"\{\{server:([\w-]+)\}\}", lambda m: own.get(m[1], {}).get("api") or doc_server, t)
    left = re.findall(r"\{\{[^}]*\}\}", t)
    if left:
        sys.exit(f"overlay/overview.md: unfilled placeholders {left}")
    return t.strip()


def j(v):
    return json.dumps(v, sort_keys=True, default=str)


def rename_refs(node, renames):
    if isinstance(node, dict):
        return {k: (("#/components/schemas/" + renames[v[21:]]) if k == "$ref" and isinstance(v, str)
                    and v.startswith("#/components/schemas/") and v[21:] in renames else rename_refs(v, renames))
                for k, v in node.items()}
    if isinstance(node, list):
        return [rename_refs(v, renames) for v in node]
    return node


def main(site):
    specs = {s: yaml.load(open(os.path.join(site, "specs", s + ".yaml"), encoding="utf-8"), Loader=Loader) for s, _, _ in SERVICES}
    base = copy.deepcopy(specs[SERVICES[0][0]])
    merged = {k: v for k, v in base.items() if k not in ("paths", "components", "tags", "info")}
    merged["info"] = {**base["info"], "title": "eHealth API"}
    schemas, owner, tags, tag_owner, paths = {}, {}, [], {}, {}
    intro, report = [], {"renamed_schemas": {}, "renamed_tags": {}, "variants": []}
    versions, env = {}, None

    for svc, key, title in SERVICES:
        doc = specs[svc]
        # schemas: share identical, rename clashing
        # (repeat until stable: a schema that points to a renamed one differs too)
        renames = {}
        while True:
            own = rename_refs((doc.get("components") or {}).get("schemas") or {}, renames)
            more = {n: f"{n}__{key}" for n, s in own.items() if n not in renames and n in schemas and j(schemas[n]) != j(s)}
            if not more:
                break
            renames.update(more)
        doc = rename_refs(doc, renames)
        for name, sch in ((doc.get("components") or {}).get("schemas") or {}).items():
            name = renames.get(name, name)
            if name not in schemas:
                schemas[name] = sch; owner[name] = svc
        if renames: report["renamed_schemas"][svc] = sorted(renames)
        # tags
        tag_renames = {}
        for t in doc.get("tags") or []:
            if t["name"] in tag_owner and j(t) != j(next(x for x in tags if x["name"] == t["name"])):
                tag_renames[t["name"]] = f"{t['name']} ({title})"
                t = {**t, "name": tag_renames[t["name"]]}
            if t["name"] not in tag_owner:
                tags.append(t); tag_owner[t["name"]] = svc
        if tag_renames: report["renamed_tags"][svc] = tag_renames
        # paths
        for p, item in (doc.get("paths") or {}).items():
            item = copy.deepcopy(item)
            for m, op in item.items():
                if m in METHODS and isinstance(op, dict):
                    op["x-esoz-service"] = svc
                    op["tags"] = [tag_renames.get(t, t) for t in op.get("tags") or []]
            if p not in paths:
                paths[p] = item; continue
            tgt = paths[p]
            for m, op in item.items():
                if m not in METHODS or not isinstance(op, dict):
                    if m not in tgt: tgt[m] = op
                    continue
                if m not in tgt:
                    tgt[m] = op
                else:   # same METHOD + path already owned by an earlier service -> variant leaf
                    vp = f"{p}~{key}"
                    vitem = paths.setdefault(vp, {})
                    if item.get("parameters"):
                        vitem["parameters"] = item["parameters"]
                    vitem[m] = op
                    report["variants"].append({"method": m.upper(), "path": p, "owner": tgt[m]["x-esoz-service"], "variant": svc, "key": key})
        # intro
        d = (doc.get("info") or {}).get("description") or ""
        intro.append(f"## {title}\n\n" + re.sub(r"(?m)^(#{1,5}) ", r"#\1 ", d).strip())
        versions[svc] = str((doc.get("info") or {}).get("version") or "")
        env = env or (re.search(r"Environment:\W*([A-Za-z]+)", d) or [None, None])[1]

    doc_server = ((merged.get("servers") or [{}])[0].get("url") or "").rstrip("/")
    hosts = json.load(open(SERVICE_SERVERS, encoding="utf-8")) if os.path.exists(SERVICE_SERVERS) else {}
    own = {svc: (((hosts.get(svc) or {}).get("hosts") or {}).get(doc_server) or {}) for svc, _, _ in SERVICES}
    titles = {svc: t for svc, _, t in SERVICES}
    for path, item in paths.items():
        for m, op in item.items():
            svc = op.get("x-esoz-service") if m in METHODS and isinstance(op, dict) else None
            if svc and own.get(svc):
                auth_page = m == "get" and path.split("~")[0] in (hosts[svc].get("auth_paths") or [])
                url = own[svc].get("auth" if auth_page else "api")
                if url:
                    op["servers"] = [{"url": url, "description": titles[svc]}]
            pre = SUMMARY_PREFIX.get(op.get("x-esoz-service")) if m in METHODS and isinstance(op, dict) else None
            if pre and op.get("summary") and not re.match(rf"{re.escape(pre)}\b", op["summary"], re.I):
                op["summary"] = f"{pre}. {op['summary']}"
    merged["info"]["description"] = overview(versions, env, own, doc_server) or "\n\n".join(intro)
    merged["tags"] = tags
    merged["paths"] = paths
    merged["components"] = {**(base.get("components") or {}), "schemas": schemas}
    # a $ref the merge broke (one already missing in the service spec itself is left as delivered)
    own_missing = {n for d in specs.values() for n in set(re.findall(r'"#/components/schemas/([^"]+)"', j(d)))
                   - set(((d.get("components") or {}).get("schemas") or {}))}
    dangling = sorted(set(re.findall(r'"#/components/schemas/([^"]+)"', j(merged))) - set(schemas) - own_missing)
    if dangling:
        sys.exit(f"{len(dangling)} $ref(s) point to no schema: " + ", ".join(dangling))
    for svc, _, _ in SERVICES:
        os.remove(os.path.join(site, "specs", svc + ".yaml"))
        js = os.path.join(site, "scalar-docs", svc + ".json")
        if os.path.exists(js): os.remove(js)
    with open(os.path.join(site, "specs", OUT + ".yaml"), "w", encoding="utf-8") as f:
        yaml.dump(merged, f, Dumper=Dumper, sort_keys=False, allow_unicode=True, width=10**9)
    json.dump(report, open(os.path.join(site, "merge-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    n_ops = sum(1 for it in paths.values() for m in it if m in METHODS)
    print(f"  merged: {len(paths)} paths, {n_ops} operations + {len(report['variants'])} variants, {len(schemas)} schemas "
          f"({sum(len(v) for v in report['renamed_schemas'].values())} renamed), {len(tags)} tags")


if __name__ == "__main__":
    main(sys.argv[1])
