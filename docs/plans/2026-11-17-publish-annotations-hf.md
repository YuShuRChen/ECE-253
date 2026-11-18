# Publish the current annotation draft batch to Hugging Face

User authorized uploading the current 100-frame batch to CourtRef/ece-253.

1. Verify all 100 native frame hashes, selected proposed labels, 90/10 ordering,
   session separation and original source hashes. Keep every human label field
   pending. Read the current private dataset revision before writing.
2. Prepare an explicit upload allowlist: current frame PNGs and manifest, current
   proposed/split/exclusion JSON, small source/split metadata, fixed conversion
   recipe and dataset card. Exclude exploratory candidates, runs, models, tokens,
   generated review images and retired experimental data. Preserve remote raw MOVs.
3. Upload one versioned batch with a parent-commit guard. Re-download every selected
   file at the returned immutable revision and compare SHA-256; verify raw source
   tree metadata is unchanged. Keep repository visibility unchanged.
4. Pin the verified revision and update README/storage/annotation instructions,
   including exact restoration commands and the fact that these are AI drafts,
   not human-approved training or evaluation labels. Do not commit/push GitHub.

## Completed

- Uploaded 100 native PNGs and the explicitly selected metadata/label/recipe files:
  117 files total, 679,086,298 bytes. The raw recording tree and private visibility
  remain unchanged; no models, exploratory candidates or retired results uploaded.
- Re-downloaded all 117 files at immutable revision `1c45e18a486fd40770e54011b4af55fa37709a94` and verified
  byte sizes/SHA-256. The annotation JSON equals the local source exactly.
- Updated the storage pin, release receipt and README/restoration instructions.
  Every human label field remains pending; no training/scoring approval implied.
- No GitHub commit or push performed.
