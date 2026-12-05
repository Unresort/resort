# Outfit catalog importer

Python 3.10+; standard library only. Import only packs and feeds whose creators authorize redistribution. The importer does not crawl HTML or discover protected endpoints.

Manifest example (replace placeholders with actual authorized files):
```json
{"outfits":[{"name":"Example outfit","creator":"Original creator","character":"Male","version":"Legacy","file":"example.json","image":"example.webp"}]}
```

From the repository root:
```bash
python tools/import_outfits.py --pack /path/to/pack/manifest.json --authorized
python tools/import_outfits.py --pack /path/to/pack/manifest.json --authorized --apply
```

For an approved HTTPS JSON feed, use `--feed <approved-feed-url>` instead of `--pack`. Same-origin assets only, no redirects, with a half-second delay per request. Dry run is the default. `--apply` writes the catalog and assets locally. Review the results, commit `outfits-public.json` and `outfit-assets/`, and push to deploy. Configurations are preserved byte-for-byte and deduplicated by SHA-256. Creator names are retained. Image signature checks are not full image decoding or malware scanning. Game compatibility is not verified. A scheduled GitHub Actions workflow is installed. It checks at approximately 15-minute intervals, subject to GitHub scheduling delays. To activate it, open the repository Settings → Secrets and variables → Actions → Variables, set OUTFIT_FEED_URL to a creator-approved HTTPS JSON manifest URL and OUTFIT_FEED_AUTHORIZED to true. Leave these variables unset until redistribution rights are confirmed. Manual runs are available under Actions → Authorized outfit catalog sync. Failed validation prevents the entire batch from being published. The workflow does not delete existing outfits, and identical configuration bytes are deduplicated. A static site deploy follows a successful push.
