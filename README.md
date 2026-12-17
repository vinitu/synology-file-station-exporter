# Synology File Station Exporter

Prometheus exporter for shared folders visible through Synology File Station. It requests `volume_status` from the File Station API on every scrape and exposes `/metrics` on port 9800. `/healthz` checks the HTTP process. `synology_filestation_scrape_success` reports DSM failures separately from HTTP health.

## Metrics

- `synology_filestation_shares` counts accessible shares.
- `synology_filestation_volume_total_bytes{share="..."}` reports volume capacity.
- `synology_filestation_volume_free_bytes{share="..."}` reports volume free bytes.
- `synology_filestation_volume_readonly{share="..."}` reports the read-only flag.
- `synology_filestation_scrape_success` and `synology_filestation_scrape_duration_seconds` describe each collection.

Space belongs to a volume, not a share. Multiple shares on one volume report the same capacity: do not sum these metrics across shares. Values are omitted when DSM does not return the corresponding field.

## Configuration

Set `SYNOLOGY_BASE_URL`, `SYNOLOGY_USERNAME`, `SYNOLOGY_PASSWORD`. Set `SYNOLOGY_CA_FILE` to a trusted PEM certificate when DSM uses a private CA. `SYNOLOGY_INSECURE_TLS=true` accepts a self-signed certificate without verifying its identity. `SYNOLOGY_TIMEOUT` defaults to 30 seconds and `PORT` to 9800. Store credentials in a secret manager.

```sh
python exporter.py
python -m unittest discover -s tests -v
```

This independent project uses the DSM File Station API and inherits the configured user's access restrictions.

## Releases

After tests pass on `main`, CI publishes a multi-architecture image with both `sha-<commit>` and `v<major>.<minor>.<patch>` tags, then creates the matching GitHub Release. Pull requests from `major/` or `breaking/` branches bump major; `feature/` or `features/` bump minor; other changes bump patch. A rerun reuses the version already attached to the commit. Existing SHA-pinned deployments remain valid.
