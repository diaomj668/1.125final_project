# Final deliverables

- `review-grounded.zip`: priority independent-review bundle, 20 anonymous pairs with equal catalog access.
- `review-plain.zip`: 20 request-only pairs. Claude declined to invent plans without records; this is a different information condition.
- `PRESENTATION_NOTES.md`: English speaking outline for the seven-slide final presentation saved in the owner's Spaces library.
- `../evaluation/final_report.md`: actual automated comparison findings, limitations and usage.

Each reviewer ZIP includes `index.html`, anonymous Markdown packets and an empty score sheet. Open the HTML locally, enter a reviewer alias, rate feasibility and usefulness, add evidence, then download CSV before closing. It sends nothing to a server and does not preserve unsaved edits after closing.

Give reviewers only the anonymous bundle and rating protocol, not the named system outputs or private identity key. Human ratings are still pending and must come from independent people. The private A/B keys remain on the project owner's computer and are ignored by Git.

Return actual CSVs to the owner, then import them using scripts/import_scores.py and regenerate summaries as documented in evaluation/PROTOCOL.md. No scores are prefilled.
