# Overview section: changes

The four service intros (General MIS, Medical Events, eHealth PIS, eHealth Trusted PIS) are replaced by one
"Overview" section (`overlay/overview.md`). The intros are identical in all four environments except Version and
Environment, so one template serves all of them.

| # | Change |
|---|---|
| 1 | "Environment: <ENV>" once, above the table. One table of services: Service, Version, What it covers. Versions come from each service. Service names without "eHealth" |
| 2 | Service of a method: `PIS.` prefix — PIS, `TRUSTED PIS.` — Trusted PIS, no prefix — MIS |
| 3 | "Public and private methods" — from the PIS "Docs Structure"; now for the whole document, refers to the Accessibility row of the metadata table |
| 4 | "API Conventions" — API Design Principles and the four copies of API Conventions in one section; Nebo #15 mentioned once |
| 5 | "Access to medical data" — Medical Events access text (scopes, ABAC, approvals, forbidden groups) and "About ABAC" / "About Forbidden Groups filtration" in one list; ABAC, approvals, forbidden groups marked "Medical Events" |
| 6 | "Medical Events: asynchronous POST methods" — from the Medical Events list |
| 7 | "MIS: context switching for end users" — from General MIS |
| 8 | Removed: per-service Version / Environment lines, links between the old documents, "Read more about eHealth API Manifest", the PIS hosts table (PIS methods now carry their own server, see `docs/merged-build.md` 5a), the Access policy image (external image host), old tag sentences "There are public methods presented to work with …" |
| 9 | Fixed: typos ("dataverifi", "limitate", "recieved", "specifinig", Cyrillic letter in "Based"); ABAC example path `/api/patients/...`; link to Get roles |
| 10 | Old intro links (`/<service>/description/...`, `/description/<service>`) redirect to the matching Overview subsection |
