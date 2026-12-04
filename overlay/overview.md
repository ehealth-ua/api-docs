<!-- Merged-document overview (info.description), used by build/merge_services.py.
     {{version:<service>}} = that service's info.version; {{environment}} = from the service descriptions. -->
## Overview

eHealth API is the API of the Ukrainian Health Services government institution back-end.
This document combines four API specifications:

| Service | What it covers | Version |
|---|---|---|
| General MIS | Master Patient Index (MPI); registries of medical institutions and doctors; Partnership Relation Management (PRM) — business relations between these three entities | {{version:general-mis}} |
| Medical Events | Patients' medical data | {{version:medical-events}} |
| eHealth PIS | Patient sign-in and sign-up with OAuth flow, including by a confidant person; patient data management (person details, authentication methods, declarations, etc.) | {{version:ehealth-pis}} |
| eHealth Trusted PIS | Patient sign-in and sign-up for trusted PIS, including by a confidant person; patient data management | {{version:ehealth-trusted-pis}} |

Environment: **{{environment}}**

Each method starts with a metadata table: ESOZ API ID (a link to the method's Confluence
page), Scope, Auth and Accessibility. All methods are REST.

### Public and private methods

The document contains both public (usually `/api/...`) and private methods. If you integrate
as an external API consumer, use only methods with **Accessibility: Public** in their
metadata table.

### API Design Principles

This API follows the [Nebo #15 API Design Manifest](https://github.com/Nebo15/playbook/blob/master/api-design.md):
standard HTTP verbs (`GET` to read, `POST` to create, `PUT`/`PATCH` to update, `DELETE` to
remove), snake_case field names, and the response envelope described in API Conventions.

**Pagination.** A list endpoint that supports cursor pagination returns a `paging` object:
`limit`, `size` (items in this page), `has_more`, and a `cursors` object with
`starting_after`/`ending_before`. Pass the last item ID as `starting_after` to fetch the next
page, or `ending_before` for the previous one.

**Validation errors.** A 422 validation error returns `error.invalid` — an array of
`entry_type`/`entry`/`rules` objects: `entry_type` names the kind of input that failed (for
example `json_data_property`), `entry` is its path (for example `$.cvv`), and `rules` lists
each failed rule with its name and a human-readable description.

### API Conventions

**Request ID.** Send a request-tracing value in the `X-Request-ID` header; the same value is
echoed back in every response, in the `meta.request_id` field. Quote it when reporting an
issue so support can locate the exact request server-side.

**Idempotency Key.** For requests that support safe retries, send a client-generated value in
the `X-Idempotency-Key` header; a repeated request with the same key and body returns the
original response instead of re-executing the operation. The response echoes it back in
`meta.idempotency_key`.

**Error format.** Every error response follows the same envelope: `meta` (as above) plus an
`error` object with `type` (a machine-readable error code) and `message` (a human-readable,
developer-facing description).

### Access to medical data

All medical data stored in eHealth belongs to the patient and must be properly protected.
eHealth limits access to it on several levels:

1. **Scopes.** Only an authenticated user with the appropriate scope can call a method. The
   required scope is shown in each method's metadata table. Scopes available to a user role
   are returned by [Get roles](/tag/user-role-ent-069/GET/admin/roles); see also
   [Scopes data model](https://e-health-ua.atlassian.net/wiki/spaces/EH/pages/583404101/Scopes+model).
2. **Medical Events: attribute-based access control (ABAC).** Access to patient medical data
   is also checked against [ABAC rules](https://e-health-ua.atlassian.net/wiki/spaces/EH/pages/17049388207/ABAC+rules+EN).
   List routes do not cut out the items a user is not allowed to see — the user has to narrow
   the list with filters so that an ABAC rule allows it:
   - `GET /api/patients/{patient_id}/conditions` requires access to ALL the patient's medical
     data, otherwise it returns 403;
   - `GET /api/patients/{patient_id}/conditions?episode_context={episode_id}` succeeds if one
     of the ABAC rules allows access to that episode.
3. **Medical Events: patient approvals.** A patient can grant a specific user access to
   specific episodes. With such an approval the user can view the episode and its nested
   entities.
4. **Medical Events: forbidden groups.** After ABAC allows access, the response of some routes
   is additionally filtered by forbidden groups — see
   [Medical Events filtration by Forbidden groups](https://e-health-ua.atlassian.net/wiki/spaces/EH/pages/5056954517/Medical+Events+filtration+by+Forbidden+groups+EN).

### Medical Events: asynchronous POST methods

POST methods of Medical Events are processed asynchronously.

### MIS: context switching for end users

A doctor may work at several institutions. Fetch the list of the user's work contexts and
apply the `legal_entity_id` filter on every request where this parameter is available, so the
end user always knows in which context the entities are managed. If the API returns only one
work context, you may hide the context picker.

### PIS: hosts

eHealth PIS and eHealth Trusted PIS methods are served from these hosts:

| Environment | Host |
|---|---|
| DEMO | https://auth-demo.ehealth.gov.ua |
| PREPROD | https://auth-preprod.ehealth.gov.ua |
| PROD | to be confirmed |
