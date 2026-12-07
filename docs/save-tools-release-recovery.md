# Release recovery checklist

The December 7 handoff describes files not present on GitHub main. Do not deploy this branch as a replacement for the live site. Recover the complete Claude source tree or download the exact Vercel deployment artifacts first. Preserve the deployed root redirect and all service prices. Do not recreate missing pages with simulated console features.

## Release gates
1. Recover D1-D5 files, compare SHA-1 values, include all routes and existing landing pages, API and analytics assets in a preview deployment. Verify production settings before promotion (no src output directory).
2. Run `node scripts/check-save-tools.mjs` at the recovered root and `node scripts/check-save-tools.mjs --live https://<preview-host>`. Test each tool with authorized known-good fixtures, including invalid data, round-trip output and real console compatibility where claimed. A route check does not prove tool functionality.
3. Register authorized ZIPs using `node scripts/register-save.mjs "Game title" path/to/save.zip --confirm-distribution-rights`. Verify source rights, safety and console/game compatibility; do not add empty placeholders. Run one registration at a time. The catalog can remain empty until genuine files are supplied.
4. Do not collect payment for a tool until it is verified. A Discord modal is not a paywall. Use server-side checkout verification and customer authentication, with paid operations performed on a protected backend; keep secrets in environment variables, not browser JavaScript. Test unpaid, expired, refunded and authorized access. No real checkout has been configured in this branch.
5. Run `node scripts/prepare-save-seo.mjs` against the recovered files. Manually review heading levels H1/H2/H3. OpenSEO audit c71c2f8e-eb81-4083-92b5-4262efd6004e identified missing meta description and skipped heading levels on the save hub. Add only verified public routes to sitemap.
6. Set CEO_PASSWORD in Vercel (strong unique secret, minimum 20 characters), enable HTTPS and verify unauthorized requests return 401. Dashboard links are not live analytics totals. Connect GA4 and Search Console, respect consent, verify actual traffic events and distinguish clicks from paid orders.
7. Use source-specific campaign links from the CEO dashboard. Promote verified features and compatibility only; avoid artificial engagement or unverifiable guarantees.
8. Promote the complete verified preview and rerun route checks against production. Preserve a rollback deployment.
