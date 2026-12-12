# Public information v1 candidate contract

Optional release overlay; not a deployed public API. The existing website and approved works remain authoritative. The current snapshot covers exactly the registry's published portfolio, not private research, planned publications, an exhaustive personal bibliography or all possible intellectual relationships. Entry point: /insights/public-information/v1/index.json. It identifies publications.json, offerings.json and schema.json. Discoverable via HTML link rel=alternate type=application/json on home, Research and catalogue. llms.txt is optional, generated, not a universal search or agent protocol. No Atom feed is deployed in either release option.

## Field provenance and availability

| Fields | Origin and meaning |
|---|---|
| id, type, standing, title, subtitle, publication_date, date_precision, authors/ORCID, associations | Authoritative published registry; day/month precision preserved; stable work ID, not edition ID. |
| publisher | Approved page's structured publisher if present, otherwise registry; do not conflate repository or individual publication with Epistamate Research. |
| canonical_url | Registry canonical destination; external essays point to their author's site. |
| summary | Approved catalogue description, never relabelled abstract. |
| abstract / abstract_status | Existing verified visible abstract or executive-summary excerpt on authoritative page, preserving complete paragraph text; previously shorter structured excerpt reconciled. Null means not included, not proof no abstract exists. |
| citation | Exact visible suggested citation with insignificant HTML whitespace normalised; supplement with separate canonical and edition fields, never fabricate a DOI or imply a citation to itself. |
| review_status | Explicit registry/page standing such as preprint or unreviewed; null does not mean peer-reviewed or unreviewed. |
| rights | Actual scoped reuse notice and licence URL where visible; null does not mean unrestricted or prohibited. Third-party exclusions remain. |
| material_qualifications | Verbatim scope-section paragraphs where represented; absence not absence of limitations; abstract and full work still authoritative. |
| editions, current_edition_id | Registry order and exact labels, optional edition date/DOI; version-specific external URLs. Missing date stays missing; do not infer from latest version. |
| artifacts | Registry artifact identity and standing; for current local PDF, SHA-256 verified against approved release record, byte length, media type, pages, public URL. Historical metadata may lack retrievable bytes. |
| presentation | Current website display cover identity/hash, explicitly not a work or edition change. |
| investigations, series, relationships | Registry associations only, typed directed relationships and actual recorded reason if present. No implied independent corroboration. None recorded in collection is different from none exist. |
| availability, provenance | Explicit source/coverage indicators; distinguish missing/not reported from bounded absence in published collection. |

Schema Draft 2020-12 provides closed shapes for index, snapshot and offerings. Generation verifies actual page/registry/approved bytes and cross-record references. Public URLs only; no build paths, manifest pointers, private research, release-authority internals or unpublished records. Changes in public information do not create publication events. The snapshot_sha256 is SHA-256 of the UTF-8 JSON object *without that field*, sorted keys recursively, ensure_ascii=False and compact separators (Python JSON convention). It is content identity, not a timestamp or statement of intellectual change. Existing approval/release evidence can describe actual meaning: a new approved edition/work, approved correction or presentation-only change such as the prior cover artwork PR. If evidence does not establish the meaning, report observed difference only. No historical event reconstruction or durable event ledger in this tranche; original Atom experiment retained separately.

Offerings are nine enquiry routes, not nine commercially available products. Descriptions and indicative arrangements extract authoritative page paragraphs; status/conditions are explicitly bounded interpretations; exact enquiry mailto link and subject, where present, recovered from the page. Early-access Research Workspace is a local-first single-user implementation; exploratory advisory/assurance/strategy or Reasoning View routes are not guaranteed deployed services. Confirm suitability, scope, availability, commercial terms and confidentiality through professional enquiry. No transmission, booking, intake or tool invocation.

Regeneration: use existing two Node generators, then Python generate_public_information.py and --check. Existing release verification adds schema/contract/boundary checks. Explicit policy flags control public-information and llms navigation; production core without overlay is valid independently. No WebMCP registration, MCP or semantic retrieval in this release. Public info enabled only if explicitly approved following independent examination.
