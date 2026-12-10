#!/usr/bin/env python3
"""Confluence tree overlay: rebuild the sidebar to the ESOZ Confluence structure (3 tiers).

    build/apply_confluence_tree.py tree     <site-dir> [overlay/confluence-tree.json]   # before prebuild
    build/apply_confluence_tree.py relink   <site-dir>                                  # after prebuild, then prebuild again
    build/apply_confluence_tree.py variants <site-dir>                                  # after the last prebuild

Works on per-service specs (specs/<service>.yaml) and on the merged document (build/merge_services.py), where every
operation carries `x-esoz-service` and same-METHOD+path operations of other services are path items "<path>~<key>".

Tiers: x-tagGroups group = Confluence category ("Personal info: entities") > tag = entity ("Person [ENT-050]") >
operations in Confluence page order. Deeper Confluence levels ('REST API <Entity>' folder, sub-folders, RC sub-pages)
fold into the entity until Scalar renders more than 3 tiers. assets/scalar-collapsible-groups.js makes the group
headers collapsible (stock Scalar renders them as static labels).

tree:     mapped operations (and variants) get their entity as only tag; unmapped ones keep their old tag in a last
          group; paths reordered to Confluence order; every '## '/'### ' section of the old tag descriptions moves to
          the entity its operation links point to (majority) or, without links, to the entity of the operation whose
          summary matches the section title. Nothing is dropped. Report -> <site>/confluence-tree-report.json.
relink:   in-doc operation links and old URLs -> the operation ids Scalar generated (variants: <main id>~<key>);
          writes assets/confluence-tree-redirects.js (old /<service>/tag/<any>/METHOD/path -> new URL).
variants: Scalar generates the variant leaves itself (path key "<path>~<key>" -> id …/METHOD/path~key); this step titles
          them for their consumer ("PIS. …") and sorts each entity's leaves into Confluence order. The Scalar fork
          strips "~<key>" from every shown or sent URL (build/suffix_keys_patch.py).
"""
import collections
import difflib
import hashlib
import json
import os
import re
import sys

import yaml

Loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
from yaml_io import Dumper  # quotes number-like strings (YAML 1.2 readers)
METHODS = ("get", "post", "put", "patch", "delete", "head", "options")
SERVICES = ("medical-events", "general-mis", "ehealth-pis", "ehealth-trusted-pis")
SECTION = re.compile(r"(?m)^(?=#{2,3} )")
LATIN_HOMOGLYPHS = str.maketrans("АВЕКМНОРСТХаеорсух", "ABEKMHOPCTXaeopcyx")
UNPLACED = "Not in Confluence yet"
OP_LINK = re.compile(r"/#?/?(" + "|".join(map(re.escape, SERVICES)) + r")/tag/[^/\s)\"']+/(GET|POST|PUT|PATCH|DELETE)(/[^\s)\"'#?]*)")


def load(p):
    return yaml.load(open(p, encoding="utf-8"), Loader=Loader)


def dump(doc, p):
    with open(p, "w", encoding="utf-8") as f:
        yaml.dump(doc, f, Dumper=Dumper, sort_keys=False, allow_unicode=True, width=10**9)


def clean_name(s):
    # Confluence titles mix Cyrillic look-alikes into Latin words ("Approval Аpp"): fix them inside Latin words only
    return re.sub(r"\b\w+\b", lambda m: m.group(0).translate(LATIN_HOMOGLYPHS) if re.search(r"[A-Za-z]", m.group(0)) else m.group(0), s)


def slug(s):
    return re.sub(r"[^\w]+", "-", s.lower()).strip("-")


def words(s):
    return set(re.findall(r"[a-z]{3,}", (s or "").lower()))


VARIANT = re.compile(r"~(mis|me|pis|tpis)$")


def split_key(p):
    """'/oauth/tokens~pis' -> ('/oauth/tokens', 'pis'); a plain path -> (path, None)."""
    m = VARIANT.search(p)
    return (p[:m.start()], m.group(1)) if m else (p, None)


def iter_ops(doc, file_svc):
    """(service, METHOD, real path, operation, variant key or None) for every operation and variant."""
    for pk, item in (doc.get("paths") or {}).items():
        p, key = split_key(pk)
        for m, op in (item or {}).items():
            if m in METHODS and isinstance(op, dict):
                yield op.get("x-esoz-service", file_svc), m.upper(), p, op, key


def specs(site):
    return [(n[:-5], os.path.join(site, "specs", n)) for n in sorted(os.listdir(os.path.join(site, "specs"))) if n.endswith(".yaml")]


def tree(site, overlay_path):
    ov = json.load(open(overlay_path, encoding="utf-8"))
    mp = os.path.join(os.path.dirname(overlay_path), "manual-placement.json")
    manual = json.load(open(mp, encoding="utf-8"))["ops"] if os.path.exists(mp) else {}
    report = {}
    for file_svc, path in specs(site):
        doc = load(path)
        present = {(s, m, p) for s, m, p, _, _ in iter_ops(doc, file_svc)}
        target, rank, all_tags = {}, 0, {}       # (svc, METHOD, path) -> (rank, group, tag, tag url)
        for g in ov["groups"]:
            for t in g["tags"]:
                tname = clean_name(t["name"])
                all_tags.setdefault(tname, (g["name"], t["url"]))
                for o in t["ops"]:
                    k = tuple(o["op"].split(" ", 2))
                    if k in present:
                        target[k] = (rank, g["name"], tname, t["url"]); rank += 1
        # operations without a Confluence page: manual entity (overlay/manual-placement.json), then every
        # '<path>/decoded-payload' joins the entity of its operation, right after it
        last = collections.defaultdict(lambda: -1)
        for r, _g, tname, _u in target.values(): last[tname] = max(last[tname], r)
        n_manual = n_payload = 0
        for key, tname in sorted(manual.items()):
            k = tuple(key.split(" ", 2))
            if k in present and k not in target:
                if tname not in all_tags: sys.exit(f"manual-placement: unknown entity {tname!r} for {key}")
                last[tname] += 0.001
                target[k] = (last[tname], all_tags[tname][0], tname, all_tags[tname][1]); n_manual += 1
        for k in sorted(present):
            s, m, p = k
            parent = (s, m, p[: -len("/decoded-payload")])
            if k not in target and p.endswith("/decoded-payload") and parent in target:
                r, gname, tname, turl = target[parent]
                target[k] = (r + 0.0005, gname, tname, turl); n_payload += 1
        groups = []
        for g in ov["groups"]:
            used = {tname for _r, _g, tname, _u in target.values()}
            gtags = list(dict.fromkeys((clean_name(t["name"]), t["url"]) for t in g["tags"] if clean_name(t["name"]) in used
                                       and all_tags[clean_name(t["name"])][0] == g["name"]))
            if gtags: groups.append((clean_name(g["name"]), g["url"], gtags))

        old_tags = {t["name"]: t for t in doc.get("tags") or []}
        ops_by_old_tag, new_tag_of = collections.defaultdict(list), {}
        for s, m, p, op, _ in iter_ops(doc, file_svc):
            ops_by_old_tag[(op.get("tags") or [None])[0]].append((s, m, p, op.get("summary") or ""))
            hit = target.get((s, m, p))
            if hit:
                op["tags"] = [hit[2]]; new_tag_of[(s, m, p)] = hit[2]
        still_used = {(op.get("tags") or [None])[0] for _, _, _, op, _ in iter_ops(doc, file_svc)}

        # move description sections of the old tags
        new_desc, kept_desc, moves = collections.defaultdict(list), collections.defaultdict(list), []
        for tname, tag in old_tags.items():
            desc = tag.get("description") or ""
            if not desc.strip(): continue
            parts = SECTION.split(desc)
            pre, sections = (parts[0], parts[1:]) if not parts[0].lstrip().startswith("#") else ("", parts)
            placed = []
            for sec in sections:
                title = sec.splitlines()[0].lstrip("#").strip()
                votes = collections.Counter(new_tag_of.get((s, m, p.rstrip("/") or "/")) or new_tag_of.get((s, m, p)) for s, m, p in OP_LINK.findall(sec))
                votes.pop(None, None)
                dest, how = (votes.most_common(1)[0][0], f"op links {dict(votes)}") if votes else (None, None)
                if not dest:
                    best = max(((difflib.SequenceMatcher(None, title.lower(), sm.lower()).ratio() + len(words(title) & words(sm)), (s, m, p))
                                for s, m, p, sm in ops_by_old_tag[tname] if (s, m, p) in new_tag_of), default=(0, None))
                    if best[1] and best[0] >= 1.0:
                        dest, how = new_tag_of[best[1]], f"title matches op {best[1][1]} {best[1][2]}"
                placed.append((sec, title, dest, how))
            # boilerplate that only repeats the entity name ("There are public methods presented to work with X data.")
            pre = BOILERPLATE.sub("", pre)
            # no link / title match: the entity that received most of this old tag's operations
            dominant = collections.Counter(new_tag_of.get((s, m, p)) for s, m, p, _ in ops_by_old_tag[tname])
            dominant.pop(None, None)
            dominant = dominant.most_common(1)[0][0] if dominant else None
            placed = [(sec, title, dest or dominant, how or ("most operations of the old tag" if dominant else None))
                      for sec, title, dest, how in placed]
            if pre.strip():
                first = next((d for _, _, d, _ in placed if d), None) or dominant
                placed.insert(0, (pre, "(text before the first section)", first, "follows the first section / most operations" if first else None))
            for sec, title, dest, how in placed:
                if dest:
                    new_desc[dest].append(sec.strip())
                    moves.append({"from_tag": tname, "section": title, "to_tag": dest, "why": how})
                else:
                    kept_desc[tname].append(sec.strip())
                    moves.append({"from_tag": tname, "section": title, "to_tag": tname if tname in still_used else "info.description",
                                  "why": "no operation link / no matching title"})

        tags, tag_groups = [], []
        for gname, gurl, gtags in groups:
            for tname, turl in gtags:
                body = "\n\n".join(new_desc.get(tname, []))
                tags.append({"name": tname, "description": f"Confluence: [{tname}]({turl})" + ("\n\n" + body if body else "")})
            tag_groups.append({"name": gname, "tags": [t for t, _ in gtags]})
        left = [t for t in old_tags if t in still_used]
        for t in left:
            tags.append({**{k: v for k, v in old_tags[t].items() if k != "description"}, "description": "\n\n".join(kept_desc.get(t, []))})
        orphan = [s for t, secs in kept_desc.items() if t not in still_used for s in secs]
        if orphan:
            doc.setdefault("info", {})["description"] = (doc["info"].get("description") or "") + "\n\n" + "\n\n".join(orphan)
        if left: tag_groups.append({"name": UNPLACED, "tags": left})
        doc["tags"], doc["x-tagGroups"] = tags, tag_groups

        def key(i_item):
            i, (pk, item) = i_item
            p = split_key(pk)[0]
            ranks = [target[(op.get("x-esoz-service", file_svc), m.upper(), p)][0] for m, op in (item or {}).items()
                     if m in METHODS and isinstance(op, dict) and (op.get("x-esoz-service", file_svc), m.upper(), p) in target]
            return min(ranks) if ranks else 10**6 + i
        doc["paths"] = dict(x for _, x in sorted(enumerate(doc["paths"].items()), key=key))
        doc["x-esoz-order"] = {f"{s} {m} {p}": r for (s, m, p), (r, *_rest) in target.items()}   # read by `variants`
        dump(doc, path)
        n_var = sum(1 for *_x, k in iter_ops(doc, file_svc) if k)
        report[file_svc] = {"manual_ops": n_manual, "payload_ops": n_payload, "mapped_ops": len(new_tag_of), "unmapped_ops": len(present) - len(new_tag_of), "variants": n_var,
                            "groups": [g["name"] for g in tag_groups], "description_moves": moves}
        print(f"  {file_svc}: {len(new_tag_of)} of {len(present)} operations (incl. {n_var} variants) into {len(groups)} groups / "
              f"{sum(len(g[2]) for g in groups)} entity tags (manual {n_manual}, payload {n_payload}); unmapped kept in {left}; {len(moves)} description sections placed")
    json.dump(report, open(os.path.join(site, "confluence-tree-report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    idx = os.path.join(site, "index.html")
    html = open(idx, encoding="utf-8").read()
    if "confluence-tree-redirects.js" not in html:
        html = html.replace("<script src=\"/assets/scalar.standalone.js", "<script src=\"/assets/confluence-tree-redirects.js\"></script>\n    <script src=\"/assets/scalar.standalone.js", 1)
        html = html.replace("</body>", "  <script src=\"/assets/scalar-collapsible-groups.js\"></script>\n  </body>", 1)
        open(idx, "w", encoding="utf-8").write(html)


def nav_ids(site, doc_name, doc, file_svc):
    """(svc, METHOD, path) -> docs URL id, from the navigation Scalar generated (+ ~key for variants)."""
    nav = json.load(open(os.path.join(site, "scalar-docs", doc_name + ".json"), encoding="utf-8"))["x-scalar-navigation"]
    main, tag_slugs, stack = {}, {}, [nav]
    while stack:
        n = stack.pop()
        if n.get("type") == "operation":
            main[(n["method"].upper(), n["path"])] = n["id"]
        if n.get("type") == "tag" and not n.get("isGroup"):
            tag_slugs[n["name"]] = n["id"].split("/tag/", 1)[1]
        stack.extend(n.get("children") or [])
    ids = {}
    for s, m, p, op, k in iter_ops(doc, file_svc):
        pk = f"{p}~{k}" if k else p
        if (m, pk) in main:
            ids[(s, m, p)] = main[(m, pk)]
    return ids, nav["name"]


def url_of(site, nav_id):
    """Docs URL path of a navigation id: with ONE document Scalar routes /tag/... (no document slug)."""
    return "/" + (nav_id.split("/", 1)[1] if len(specs(site)) == 1 else nav_id)


def relink(site):
    redirects = {}
    for file_svc, path in specs(site):
        doc = load(path)
        ids, doc_slug = nav_ids(site, file_svc, doc, file_svc)
        n_fixed = 0
        def fix(mt):
            nonlocal n_fixed
            i = ids.get((mt.group(1), mt.group(2), mt.group(3))) or ids.get((file_svc, mt.group(2), mt.group(3)))
            if not i: return mt.group(0)
            n_fixed += 1
            return url_of(site, i)
        def walk(x):
            if isinstance(x, dict): return {k: walk(v) for k, v in x.items()}
            if isinstance(x, list): return [walk(v) for v in x]
            return OP_LINK.sub(fix, x) if isinstance(x, str) and "/tag/" in x else x
        dump(walk(doc), path)
        for (s, m, p), i in ids.items():
            redirects.setdefault(s, {})[f"{m} {p}"] = url_of(site, i)
        print(f"  {file_svc}: {n_fixed} in-doc operation links point at the new ids")
    js = ("/* generated by build/apply_confluence_tree.py relink: old operation URL (any service prefix, any tag) -> new URL */\n"
          "(function(){var R=" + json.dumps(redirects, separators=(",", ":"), ensure_ascii=False) + ";\n"
          "var m=location.pathname.match(/^\\/([^\\/]+)\\/tag\\/([^\\/]+)\\/(GET|POST|PUT|PATCH|DELETE)(\\/.*)$/);\n"
          "if(!m||!R[m[1]])return;var id=R[m[1]][m[3]+' '+decodeURIComponent(m[4])];\n"
          "if(id&&decodeURIComponent(location.pathname)!==id)history.replaceState(null,'',id+location.search+location.hash);})();\n")
    open(os.path.join(site, "assets", "confluence-tree-redirects.js"), "w", encoding="utf-8").write(js)
    # /assets/ is cached long-term: version the URL by content (runs before the last prebuild, which re-hashes index.html)
    idx = os.path.join(site, "index.html")
    html = re.sub(r'/assets/confluence-tree-redirects\.js(\?v=[0-9a-f]+)?"',
                  '/assets/confluence-tree-redirects.js?v=' + hashlib.sha1(js.encode()).hexdigest()[:10] + '"', open(idx, encoding="utf-8").read())
    open(idx, "w", encoding="utf-8").write(html)


BOILERPLATE = re.compile(r"(?m)^There are public methods presented to work with [^\n]*\.\s*$\n?")


CONSUMER = {"ehealth-pis": "PIS", "ehealth-trusted-pis": "TRUSTED PIS", "general-mis": "MIS", "medical-events": "Medical Events"}


def leaf_title(op, svc, m, p):
    t = op.get("summary") or f"{m} {p}"
    c = CONSUMER.get(svc, svc)
    return t if t.upper().startswith(c.upper()) else f"{c}. {t}"


def variants(site):
    for file_svc, path in specs(site):
        doc = load(path)
        order = doc.get("x-esoz-order") or {}
        ids, _ = nav_ids(site, file_svc, doc, file_svc)
        jp = os.path.join(site, "scalar-docs", file_svc + ".json")
        built = json.load(open(jp, encoding="utf-8"))
        nav = built["x-scalar-navigation"]
        tag_nodes, stack = {}, [nav]
        while stack:
            n = stack.pop()
            if n.get("type") == "tag" and not n.get("isGroup"): tag_nodes[n["name"]] = n
            stack.extend(n.get("children") or [])
        titled = 0
        variant_ids = {ids[(s, m, p)]: leaf_title(op, s, m, p) for s, m, p, op, k in iter_ops(doc, file_svc) if k and (s, m, p) in ids}
        for node in tag_nodes.values():
            for c in node.get("children") or []:
                if c.get("id") in variant_ids:
                    c["title"] = variant_ids[c["id"]]; titled += 1
        # Confluence order inside every entity: main operations and variant leaves alike
        key_of_id = {i: f"{s} {m} {p}" for (s, m, p), i in ids.items()}
        for node in tag_nodes.values():
            kids = node.get("children") or []
            def rank(i):
                c = kids[i]
                return (0, order.get(key_of_id.get(c["id"], ""), 10**6 + i)) if c.get("type") == "operation" else (1, i)
            node["children"] = [kids[i] for i in sorted(range(len(kids)), key=rank)]
        json.dump(built, open(jp, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        missing = sum(1 for *_x, k in iter_ops(doc, file_svc) if k) - titled
        print(f"  {file_svc}: {titled} variant leaves titled" + (f"; {missing} NOT found in the navigation" if missing else ""))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "tree":
        tree(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(__file__), "..", "overlay", "confluence-tree.json"))
    elif cmd == "relink":
        relink(sys.argv[2])
    elif cmd == "variants":
        variants(sys.argv[2])
    else:
        sys.exit(__doc__)
