# Merged document: transformations

Every change of the merged document is a build step, not a hand edit. `build/assemble_confluence_site.sh <env> <out>`
applies all of them, in every environment (prod, preprod, stage, demo), to whatever `base/` + `dist/` contain at build time, so new, changed or removed methods get the
same treatment on the next build. After updating the specs, rebuild and walk this list.

| # | Transformation | Applied by | Data | Check after a spec update |
|---|---|---|---|---|
| 1 | Four services merged into one document; same METHOD + path in several services kept separate as `<path>~pis` / `<path>~tpis`; clashing schemas renamed `<Name>__pis` / `<Name>__tpis` | `build/merge_services.py` | — | build log: operations count = sum of the four services |
| 2 | Sidebar by Confluence structure (category → entity → methods, Confluence order) | `build/apply_confluence_tree.py tree / variants` | `overlay/confluence-tree.json` | methods left in old tags (log: "unmapped kept in") need mapping |
| 2a | Methods without a Confluence page placed in the closest entity (after its Confluence methods); every `<path>/decoded-payload` follows its method | `build/apply_confluence_tree.py tree` | `overlay/manual-placement.json` | new methods without a page stay in "Not in Confluence yet" until added to `overlay/manual-placement.json` |
| 3 | Metadata table on every linked method: ESOZ API ID (link to Confluence), Scope, Auth, Accessibility | `build/apply_confluence_links.py` | `overlay/confluence-links.json`, `overlay/auth.json` | new methods have no table until mapped and exported |
| 4 | `PIS.` / `TRUSTED PIS.` prefix in the name of every eHealth PIS / Trusted PIS method | `build/merge_services.py` (`SUMMARY_PREFIX`) | — | automatic for new methods |
| 5 | One "Overview" section instead of the four service intros; versions and environment filled in; old tag sentences that only repeat an entity name dropped, other old tag text moved to its entity | `build/merge_services.py`, `build/apply_confluence_tree.py` | `overlay/overview.md` | review when a service intro changes in `base/` (intros are identical in all four environments except Version / Environment) |
| 5a | PIS and Trusted PIS methods served from the PIS hosts of the environment (`servers` on every operation): API → `pis[-env]`, PIS sign-in / sign-up pages → `pis-auth[-env]`; stage = `-qa` | `build/merge_services.py` | `overlay/service-servers.json` | new PIS methods get it automatically; new page routes go to `auth_paths` |
| 5b | Markdown tables sized by content | `build/single_doc_site.py` | — | — |
| 6 | `~<key>` suffix hidden in shown and sent URLs | `build/suffix_keys_patch.py` | — | build log: "9 anchors ok" |
| 7 | Old `/<service>/...` URLs → 301 to the merged document | `build/gen_old_links_map.py map` → `<out>/old-links.map`, `portal/nginx.merged.conf` | `overlay/old-urls/<env>.json` (frozen snapshot per environment) | build fails if an old method has no target; after deploy `build/check_old_links.py <base-url> overlay/old-urls/<env>.json` |
