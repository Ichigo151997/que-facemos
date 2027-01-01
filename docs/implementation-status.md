# Que Facemos? — implementation checkpoint

Updated: 2027-01-01

- PR #3 merged: 831acc65de016eee837ad3e262b0d8aeb3cef258. Regression checks passed. Cloudflare failure predates these changes and remains unresolved.
- PR #4 merged: 7755317fdacec7e765dbdc75c91ba2235f21baa5. Persistent rotating source health history implemented; first scheduled persistence not confirmed.
- PR #5 merged: 554811f0ef2a2a1c7429c6cd742cd6be0b40a920. Library discovery unit tests passed; live extraction pending run 53182095753. No library event publication yet.
- Six configured sources: three verified event importers, two discovery sources, one blocked press source. Candidate directory may overlap; do not sum as unique sources.
- Last completed dry run 53180148420: 354 total, 204 active, 150 archived, 40 matches, zero validation errors; Cultura 4, UNED 25, Coruña 11 verified; La Voz 106 links and 16 review candidates; El Progreso HTTP 403. Dry run did not publish.
- Registration email delivery not confirmed. No credentials or paid services authorized.
- Municipal coverage, UI/auth security and live deployment still require independent verification.

Next: inspect live library discovery results, implement detail extraction against official ICS and registration evidence, test before enabling publication. Do not treat discovery as verified event extraction.
