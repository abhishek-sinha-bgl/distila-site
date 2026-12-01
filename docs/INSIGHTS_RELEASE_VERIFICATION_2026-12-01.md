# Insights presentation refinement — release hold

The original approved PDF is attached to this commit at `/insights/research/reimagining-job-roles-and-families/report.pdf`. Expected 1,304,183 bytes, SHA-256 d58d9fd6ac561f9d9dcc77415f62c22b17e11105527abd74a73fa1448fe6490c, Git blob 0999f9d33ea8069fae43922abe8d8a0c77c28dbd. Local recovered bytes were SHA-256 checked; cross-repository blob creation returned the exact recorded Git object identity.

## Abstract provenance
- Governed Research State for AI-Assisted Analytical Work: An Implemented Reference Architecture for Evidence-Bearing State Around Frontier Models — Full title and date recorded in the 30 November 2026 research tracker after its inspection of the published V2 manuscript. Exact abstract not recovered in this session.
- A Domain-Configurable Bidirectional Reasoning Engine for Evidence-Grounded Decision Making: Architecture and Design — Original DCBR Engine PDF, page 1; matching publication DOI printed on the manuscript; date and preprint version carried from the prior publication register.
- RegWatch: Domain-Configurable Bidirectional Reasoning as Epistemic Infrastructure for Regulatory Intelligence — Original RegWatch PDF, page 1; matching publication DOI printed on the manuscript; date and preprint version carried from the prior publication register.
- Job Family: exact opening and closing executive-summary paragraphs; the report has an executive summary rather than a separately titled abstract.

The V2 detail page is noindex and excluded from the sitemap until the original abstract is recovered. Do not merge until that source and the full release checks are verified. Preserve V1 and V2 identifiers separately. The cover SVG uses the approved PDF panel layout and canonical botanical source artwork; the exact raster cover and 1200×630 JPEG artwork should be generated from the PDF with the attached artwork script and committed. The script must verify the input digest.


## First executed browser review (0388b87)
- GitHub Actions run 46572084706: 24 real Chromium renders, 0 failures, no reported page errors or broken images, no horizontal overflow, no automatic PDF requests. Local redirect emulation returned 308 for all 39 routes. Both served and downloaded PDF SHA-256 matched the assured report.
- 56 sitemap entries; four detail pages; preview validation passed. Strict release gate failed solely on missing verified V2 abstract. Screenshots and results: https://github.com/abhishek-sinha-bgl/distila-site/actions/runs/46572084706/artifacts/15449989315
- First run generated actual cover and social artwork. These exact raster files are committed in this revision and referenced in the HTML. Cover SHA-256 3ec135b63b31f142666c907e76eff99d0f0822d3ef410ad76731529df6a0c813; social SHA-256 2044f6d38acaadbc17d83774e94e7b3140ecc7d1b4cbb8ecbc3e68378e24d6cd. Review captures from first run show provisional cover SVG; subsequent run uses committed raster.
- Final verification now checks anchor targets on the eight pages, both artwork hashes, keyboard menu and skip navigation, and actual Read PDF link request. Local emulation does not prove production Vercel redirects or third-party Zenodo availability. Keep draft until V2 abstract, final render review and external link/deployment checks are complete.

## Second executed browser review (8c67c56) and final visual correction
- Run 46572534112, artifact 15450199689: 24/24 captures; 21/21 skip-link keyboard checks; 14/14 menu keyboard open/close checks; 19 local fragment checks; 39 legacy redirect mappings; no browser test failures. Read-link request and download bytes matched the approved PDF. Both raster artwork SHA-256 checks passed. Strict gate still blocked only on V2 abstract.
- Manual inspection found that an externally hosted editorial image had not finished loading in one desktop Articles screenshot, despite the automated result. The three personal-site editorial image files have therefore been copied byte-for-byte into the Epistamate repository, with matching original Git blob identities. Article links remain unchanged. Browser QA now explicitly initiates loading all images and waits for decoding (bounded), and treats unloaded/broken images as failures.
- Final draft run should be reviewed after this local-asset correction; actual Vercel routing/external DOI navigation remains separate. Do not merge until author review and V2 abstract verification.


## Author-approved final release intake
- Apply canonical publication standards v1.2 (author directive on PR #69, comment 7301403114). The original November 2026 Job Family report remains unchanged; its first public release is edition 1.0 in structured metadata only; planned release date 1 December 2026 must be confirmed against actual deployment (update if deferred). PDF byte identity: `d58d9fd6ac561f9d9dcc77415f62c22b17e11105527abd74a73fa1448fe6490c`.
- Governed Research State Version 2.0 abstract supplied verbatim by the author, cross-checked by the author against the named Markdown and PDF originals. No fresh Zenodo retrieval claimed. Source record: `docs/governed-research-state-v2-publication-source.json`. V2 and V1 DOI preserved, title and subtitle separated, indexability restored and sitemap updated.
- New strict checks cover verbatim abstract, structured version and date, PDF title and cover, and public revision-label exclusion. Hosted preview and external destinations require actual network verification; failed probes are not waived. No production merge until consequential checks pass.
