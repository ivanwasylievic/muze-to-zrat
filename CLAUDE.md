# MŮŽE TO ŽRÁT? / Can They Eat It? — IKu Studio
## Role and scope
Claude Free assists with research, database preparation and independent evidence checks. ChatGPT/Codex coordinates implementation and reviews outputs. Ivan owns the project and approves changes. Work exclusively in this repository. Read this file explicitly at the beginning of each new chat; the normal Claude chat does not necessarily load CLAUDE.md automatically.

## Product
Android-first, offline-first, no registration. Czech and English, stable language-independent IDs. A fast searchable reference for keepers of pets, small livestock and birds: dogs, cats, rabbits, guinea pigs, goats, chickens and budgerigars are initial candidate species, not a confirmed final scope. The user searches a food, plant or substance and selects the animal species. Show a short explanation, restrictions and source traceability. Proposed technology Kotlin/Jetpack Compose/Room; technical implementation belongs to a later stage.

## Evidence and safety — initial proposed methodology, subject to veterinary review
- Assess an exact species and exact substance (including scientific plant name when relevant), not a whole animal group by analogy. Distinguish plant parts, preparation, dose/exposure, additives, life stage and health restrictions where evidence supports them.
- Use four statuses: safe under stated conditions (green), conditional/caution (amber), unsafe (red), insufficient/conflicting evidence (grey/unknown). Do not treat unknown as safe or invent doses. Absence of reported toxicity does not establish safety. Distinguish toxicity from nutritional unsuitability and choking/mechanical hazards. Do not prescribe treatments or recommend inducing vomiting.
- Prefer species-specific veterinary references, poison-control institutions, peer-reviewed research and authoritative animal nutrition guidance. Record exact URL/DOI, title, author or institution, publication date if known, date accessed, relevant section, species and which claim it supports. Verify sources directly; if unavailable mark unverified. Do not fabricate citations, copy extensive text or use AI output as evidence.
- Every assessment has draft/review status separate from hazard verdict. Keep research drafts out of production; require qualified veterinary review before publication. For suspected poisoning direct users promptly to a veterinarian; no delay while searching catalog.
- Suggested data model: item_id, canonical name CS/EN, aliases, scientific name where relevant, item form/part; species_id; verdict; explanation CS/EN; restrictions; hazards; evidence IDs; evidence gaps; reviewer and review date; version. One assessment per exact species/item/form combination. Schema is a proposal, not yet approved.
- A list of 300 candidate items is a research queue, not a verified safety database. Start with a small veterinary-reviewed pilot. Do not bulk-generate authoritative verdicts.

## Business rules
Per IKu Studio business addendum dated 2026-12-03: Free includes all supported species, all available safety verdicts and warnings, unknown results, basic search and access to veterinary guidance. Premium adds expanded profiles, filters, favorites, history and comparisons; one-time purchase, no ads, recoverable entitlement. Working price CZK 149, not final. No ads on warning/emergency screens or sensitive records. No safety information behind paywall. Do not implement ads, billing or paid services at this stage.

## Workflow
- Do not use any paid service, buy credits, install local software, or access unrelated repositories. Work in Manual mode and request explicit approval for each write. Use a separate branch per task, never change main, merge, delete existing files, modify workflows or publish without Ivan's separate approval.
- Keep tasks small and stop when limits are reached. Do not claim background execution, tests, evidence verification or results that did not actually occur. Never request or reveal access tokens.
- Write draft outputs to docs/ or research/ in the assigned branch. Report actual path, commit and unresolved evidence gaps; do not mark drafts as approved.
- Initial milestone: propose database schema and evidence/review protocol. Next: small research pilot, independently reviewed; only then implement Android. Earlier candidate catalog and detailed source materials are not yet imported into this repository; ask coordinator before duplicating or claiming their contents.
- GitHub MCP read and write tested successfully on claude-test (CLAUDE_TEST.md). Fine-grained PAT scope is limited to this repository; Contents read/write and Metadata read-only. Issue/PR permissions were not granted in the initial token. No automatic dispatch of Claude chats from GitHub is configured.
