# Que Facemos? — implementation checkpoint

Updated: 2027-01-01

- PR #3 merged: 831acc65de016eee837ad3e262b0d8aeb3cef258. Regression checks passed. Cloudflare failure predates these changes and remains unresolved.
- PR #4 merged: 7755317fdacec7e765dbdc75c91ba2235f21baa5. Persistent rotating source health history implemented; first scheduled persistence not confirmed.
- PR #5 merged: 554811f0ef2a2a1c7429c6cd742cd6be0b40a920. Library discovery unit tests passed; live extraction pending run 53182095753. No library event publication yet.
- Six configured sources: three verified event importers, two discovery sources, one blocked press source. Candidate directory may overlap; do not sum as unique sources.
- Last completed dry run 53180148420: 354 total, 204 active, 150 archived, 40 matches, zero validation errors; Cultura 4, UNED 25, Coruña 11 verified; La Voz 106 links and 16 review candidates; El Progreso HTTP 403. Dry run did not publish.
- Registration email delivery not confirmed. No credentials or paid services authorized.
- Municipal coverage, UI/auth security and live deployment still require independent verification.

- PR #6 merged at 8d8a14a. Actions tests 53182969459 and Pages 53182969390 passed. Discovery run 53182095753 found six Lugo library candidates, zero verified.
- Live read-only check of the six official details and ICS files recovered six starts and six ticket labels. Three require prior registration. All six repeat DTSTART as DTEND, so duration remains unknown. Preserve ticket evidence independently of calendar failures. 23 local tests passed. No library publication enabled.

Next: cross-check visible detail dates and venues against ICS, then validate review output before enabling publication. Check scheduled persistence separately from push dry runs.
