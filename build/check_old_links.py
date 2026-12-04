#!/usr/bin/env python3
"""After deploying the merged doc: every old /<service>/... URL must 301 to a page that answers 200.

Usage: build/check_old_links.py <base-url> [overlay/old-urls/prod.json] [--sample N]
  e.g. build/check_old_links.py https://docs.ehealth.gov.ua
Exit 1 if any old operation URL does not redirect, or redirects back to a /<service>/ path.
"""
import json
import random
import sys
import urllib.error
import urllib.parse
import urllib.request

SERVICES = ("general-mis", "medical-events", "ehealth-pis", "ehealth-trusted-pis")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def head(opener, url):
    try:
        r = opener.open(urllib.request.Request(url, method="GET"), timeout=20)
        return r.status, r.headers.get("Location")
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Location")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    base = args[0].rstrip("/")
    snap = json.load(open(args[1] if len(args) > 1 else "overlay/old-urls/prod.json"))
    n = int(sys.argv[sys.argv.index("--sample") + 1]) if "--sample" in sys.argv else 0
    urls = [f"/{svc}/tag/{t}/{m}{p}" for svc, s in snap["services"].items() for t, m, p in s["operations"]]
    urls += [f"/{svc}" for svc in SERVICES] + [f"/{svc}/models" for svc in SERVICES]
    if n:
        urls = random.sample(urls, min(n, len(urls)))
    nr = urllib.request.build_opener(NoRedirect)
    plain = urllib.request.build_opener()
    bad = []
    for u in urls:
        code, loc = head(nr, base + urllib.parse.quote(u, safe="/~-_."))
        if code != 301 or not loc or loc.lstrip("/").split("/")[0] in SERVICES:
            bad.append((u, code, loc))
            continue
        code2, _ = head(plain, urllib.parse.urljoin(base + "/", loc))
        if code2 != 200:
            bad.append((u, code, loc, code2))
    print(f"checked {len(urls)} old URLs on {base}: {len(urls) - len(bad)} ok, {len(bad)} bad")
    for b in bad[:20]:
        print("  BAD", *b)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
