# Que Facemos? — implementation checkpoint

Updated: 2027-01-01

- PR #3 merged: 831acc65de016eee837ad3e262b0d8aeb3cef258. Regression checks passed. Cloudflare failure predates these changes and remains unresolved.
- PR #4 merged: 7755317fdacec7e765dbdc75c91ba2235f21baa5. Persistent rotating source health history implemented; manual persistence confirmed, next scheduled persistence pending.
- PR #5 merged: 554811f0ef2a2a1c7429c6cd742cd6be0b40a920. Library discovery unit tests passed; live extraction pending run 53182095753. No library event publication yet.
- Six configured sources: four verified event importers, one discovery source, one blocked press source. Candidate directory may overlap; do not sum as unique sources.
- Last completed dry run 53180148420: 354 total, 204 active, 150 archived, 40 matches, zero validation errors; Cultura 4, UNED 25, Coruña 11 verified; La Voz 106 links and 16 review candidates; El Progreso HTTP 403. Dry run did not publish.
- The user confirmed receipt of the registration email during a previous signup test. No credentials or paid services authorized.
- Municipal coverage, UI/auth security and live deployment still require independent verification.

- PR #6 merged at 8d8a14a. Actions tests 53182969459 and Pages 53182969390 passed. Discovery run 53182095753 found six Lugo library candidates, zero verified.
- Live read-only check of the six official details and ICS files recovered six starts and six ticket labels. Three require prior registration. All six repeat DTSTART as DTEND, so duration remains unknown. Preserve ticket evidence independently of calendar failures. 23 local tests passed. No library publication enabled.

- PR #7 merged at f496dc1. Actions 53183359399 passed including browser smoke. Cloudflare Workers build failed again. Manual comparison of all six January 2027 detail pages confirmed matching ICS starts and Biblioteca Pública de Lugo as venue. Local validation checked 354 events without errors.

- Cloudflare correction: Workers Builds failed on PR branches #5–7 but succeeded on their main merges and 9a11afc. PR #7 and its merge have identical trees. GitHub provides no error details. The supplied log for 7ef16167-4dcc-45cf-a9c8-f95f9a403a9f confirms Wrangler 4.177.0 rejected preview because the previews block was missing. Added wrangler.json with previews enabled and a public-only dist build.

- Dry runs 53182969381 and 53183484916 confirmed library calendar extraction improved from 0 to 6 of 6 candidates. Zero published.
- PR #8 merged at c4f3b1c. Cloudflare main build passed, branch preview passed in 30s and Actions 53184120717 passed. Wrangler 4.177.0 dry run built 110 public files from a clean checkout.

- Lugo library publication enabled after checking main article title, venue, municipality, Galician date, calendar and ticket evidence. Six verified, three added and three matched Cultura records enriched. A repeat produced no changes. 28 tests passed, 357 events validated. Unknown durations remain unset.

- PR #9 merged at ab2015a. Tests 53184807929 and Workers preview passed. Source health dispatch 53184835949 saved 30 of 178 URLs in 08bc396 (22 accessible, 8 errors). The last scheduled run predates persistence.
- Fonmiña returned HTTP 400 with a Unicode hostname. Using standard IDNA for both robots and page requests recovered 96,841 bytes. This confirms reachability only. Removed the obsolete duplicate Lugo candidate. 29 tests passed.

- PR #10 merged at 8ead494. Tests 53185199228 and Cloudflare preview passed. Public Pages data contained 357 events including all six Lugo library sources. Full dry run 53185053691 confirmed 6 library events, 207 active and 150 archived across the catalog, 46 matches, no duplicates flagged or validation errors. The follow-up dry run is 53185343818.

- Import 53185343818 passed. Daily review now includes Lugo and Sarria municipal calendars and the provincial tourism agenda. Live samples showed an empty Lugo calendar, 7 Sarria days and 8 provincial records. Dates are unverified, never automatically published. 32 tests passed.
- Four Concello de Lugo URLs responded using a 22-second timeout. Down Lugo returned HTTP 503. Leave rate-limited O Vello Cárcere to the normal schedule. UNED Lugo DNS still pending.

- PR #11 merged at 09a4678. Workflow 53186488227 confirmed all four calendars readable after increasing the timeout. Lugo empty, Sarria 7 days, Deputación 8 entries and O Vello Cárcere 16 links for review. Separate www host rate limit remains unconfirmed.
- Replaced obsolete UNED Lugo DNS address with the institutional page, verified its heading and news section and confirmed extension index 41 selects Lugo.

- Sarria discovery now follows day links and groups records by official event URL. Seven days matched one Aura record at Praza da Vila. Session times and admission remain unconfirmed. Poster access disallowed by robots.txt.
- Added FaCeLa Fest on May 5–9 per facelafest.com and its 2027 poster (provincial listing starts May 6), and Caudal Fest September 17–18 per caudalfest.es. No inferred times or prices. 34 tests passed and 359 events validated.

- XuvenLugo organizer and venue confirm January 1–4, 6 and 7 only, ending January 7 despite the provincial June value. Added sensory access notes for the five existing dates with reduced noise from 18:30 to 20:30, including January 1 and 4.

- PR #12 merged at 3225fd5. Pages 53187802091 and Workers passed. Public JSON confirmed both festivals, five quieter-hour notes and 359 total records. Discovery 53187470010 grouped Sarria into one record. Lugo timed out on Actions, then returned an empty calendar on a separate check. Monitor intermittent access.

- Begonte 55th edition opening notice and visitor timetable agree on Jan 1–6, 11:00–13:00 and 16:00–19:00. Added these 12 sessions only. Later hours conflict. Provincial dates ending before opening or inconsistent with Europe/Madrid now trigger warnings. Lugo agenda retries one timeout only. 36 tests passed and 360 events validated.

- Osa do Mar in Burela confirmed September 1–5, 2027 by the organizer video at https://osadomar.com/pages/entradas-2027 (00:09–00:14). Provincial listing starts September 3. Published the organizer range without daily times or sale prices. 361 events validated.

- PR #13 merged at 5e80a31. Pages 53188974915 and Workers passed. Public JSON confirmed 361 records including 12 Begonte sessions and Osa do Mar September 1–5. Discovery 53188712896 flagged all eight provincial time discrepancies. Lugo timed out on Actions even with a retry but returned an empty calendar independently.

- Begonte organizer programme and Dec 29 notice confirm the Lugo art exhibition through January 15, the opening in Begonte that day (time unknown), and the January 30 closing ceremony at 17:00. These do not resolve visiting hours after January 6. Added all three records. 364 events validated and 38 tests passed.
- Daily discovery added Monforte (empty January grid) and Viveiro (five previous-year cards and one missing year). No automatic publication. Ribadeo loads its calendar dynamically. Foz returned 403 and Guitiriz 404.

- PR #14 merged at 3177fa4. Run 53189653628 read all six agendas with no source errors. Monforte and Lugo empty, six Viveiro cards flagged. Guitiriz homepage verified at the root and directory URL corrected.
- Ribadeo municipal Christmas programme, page 2, supplied six January 2027 entries. No inferred admission prices. Other items require venue, route or public access confirmation. The municipal RSS contains general news. No calendar feed confirmed. 370 records validated, no changes on repeat merge.

- PR #15 merged at 092dc9a. Public Pages run 53190092478 and Cloudflare Workers passed. Verified 370 records (220 active on January 1), including six Ribadeo entries and four from the Begonte organizer, plus the corrected Guitiriz homepage. The latest source health run remains manual.

Next: check scheduled history retention, verify post-Epiphany visiting hours and locate an official accessible Ribadeo calendar feed.


## 02/01/2027 — auditoría de fuentes y ejecución programada

- Consultados el historial de Actions y el estado de main (commit `1a95b695`). El 01/01 se ejecutaron con éxito los workflows programados de importación, pruebas, descubrimiento, salud de fuentes y revisión de agendas. Sus marcas horarias reales no corresponden a las 07:00 Europe/Madrid; comprobar horario y posible retraso de GitHub Actions antes de confirmar puntualidad.
- El informe de fuentes guardado el 01/01 a las 20:03 Europe/Madrid tiene 245 filas, 178 URL únicas configuradas, 30 URL comprobadas, 22 alcanzables, 8 errores y 15 filas de revisión manual. **Alcanzable no equivale a importación validada.**
- Rama de mejora: se normalizan variantes no significativas de las URL (host, esquema HTTP a HTTPS, fragmentos y slash final, preservando parámetros de consulta) para evitar recuentos duplicados y se incorpora un resumen diferenciado de filas, URL únicas, accesibilidad y errores en `source-health.json`. Pruebas unitarias añadidas; publicación automática de nuevas fuentes no habilitada.
