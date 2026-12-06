# Outfit feed activation

The public gallery accepts authorized third-party exports. Do not configure a source until the supplier confirms permission to redistribute the supplied configs and images on Resort's World, including commercial use where applicable.

## Export format

Supply UTF-8 JSON with an `outfits` array. Each record needs a stable `id`, `name`, `creator`, and `config` (raw text or a JSON object). Optional fields: `gender` (`Male` or `Female`), `versions` (`Legacy`, `Enhanced`, or both), `imageBase64` and `imageType` (`png`, `jpg`, `webp`). Images may be omitted. Preserve creator names and stable IDs across updates. Max config size: 512 KiB; max decoded image size: 4 MiB; max export size: 64 MiB. Larger exports can be split into separate local import batches.

## One-time local import

```sh
python scripts/import_outfits.py --file approved-export.json --source amethxst --dry-run
python scripts/import_outfits.py --file approved-export.json --source amethxst
```

Review the changed manifest and assets before committing `outfits-public.json` and `outfit-assets/imported/`. Never commit the original export if it includes private information. The importer preserves existing listings and updates the same source ID without duplicating it.

## Hourly synchronization

In repository Settings > Secrets and variables > Actions, create secret `OUTFIT_FEED_URL` with the approved HTTPS JSON feed URL and variable `OUTFIT_SOURCE` with the source identifier (`amethxst` for an approved Amethxst feed). Then manually run the Outfit feed sync workflow in Actions. It will validate the importer and commit changed entries. The scheduled sync runs hourly when configured; a missing configuration skips synchronization. The feed must return JSON without redirects or an interactive login. An empty feed is rejected, and omitted entries are not removed automatically; handle creator removal requests explicitly.

## Verification

Check the workflow result and confirm that the public manifest and gallery show the expected count. Test both version filters, sample config downloads, and sending a selected outfit to the order page. Live deployment depends on the hosting configuration.
