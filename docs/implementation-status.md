# Que Facemos? — implementation checkpoint

Updated: 2027-01-01

- PR #3 merged: 831acc65de016eee837ad3e262b0d8aeb3cef258. Regression checks passed on PR; Cloudflare check failed both before and after the change. Do not disable Cloudflare without diagnosis.
- sources.json: 5 configured adapters (3 event importers, 2 press discovery only), 75 candidates. Directory entries are additional and may overlap; do not sum them as unique sources.
- Last persisted import-report.json: 354 total, 204 active, 150 archived, 6 added, 40 matched existing, 0 possible duplicates, 0 validation errors. This report covers only three adapters, not the press adapters.
- Push dry-run 53180148420: in progress at checkpoint; tests passed, live extraction not yet confirmed. No publication on push dry-run.
- Source health checker rotates 30 URLs per day and currently uploads transient artifacts; reachability is not import verification.
- Registration email delivery not confirmed. No credentials or paid services authorized.
- Municipal coverage, UI/auth security and live deployment still require independent verification; no completion claim.

Next executable task: preserve source-health history across rotations, with tests; then implement and validate Biblioteca Pública de Lugo adapter against official listing and details. Check latest workflow results before integrating changes.
