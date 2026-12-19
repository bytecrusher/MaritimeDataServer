# Netcup Deployment

The workflow `.github/workflows/deploy-netcup.yml` deploys the `development` branch to `https://mds-git.derguntmar.de`.

## Required GitHub secret

Configure these secrets in GitHub under `Settings > Secrets and variables > Actions`:

- `NETCUP_SSH_PRIVATE_KEY`: private SSH key with write access to the hosting target

## Required GitHub variables or secrets

These values can be configured as repository variables or repository secrets:

- `NETCUP_SSH_HOST`: SSH host, for example `hosting157867.a2eee.netcup.net`
- `NETCUP_SSH_USER`: SSH user for the webhosting account

## Optional GitHub variables or secrets

- `NETCUP_DEPLOY_PATH`: deployment target directory. If unset, the workflow uses `/var/www/vhosts/hosting157867.a2eee.netcup.net/httpdocs/mds-git.derguntmar.de/`.
- `NETCUP_SSH_PORT`: SSH port, defaults to `22`
- `DEPLOY_PHP_BINARY`: preferred PHP binary on the hosting server. If it is not executable, the workflow falls back to common Plesk PHP paths and `php` from `PATH`.

The web server root must point to the `public/` directory below this target path.
The target must already contain public/index.php and config/config.json with
installFinished enabled. PHP and maintenance jobs must run as the deployment owner.
The SSH host key is pinned in the workflow. On rotation, verify the replacement
independently with Netcup before changing the pin. Never accept an unknown key automatically.

## Deployment behavior

### TTN webhook security

Configure a nonempty `ttnWebhookSecret` and send it in `X-MDS-Webhook-Secret`.
Existing `X-Webhook-Secret` and `X-TTN-Webhook-Secret` headers remain supported;
`X-MDS-TTN-Secret`, `X-API-Key`, and `Authorization: Bearer` also authenticate
against the webhook secret, never the shared device ingestion API key.
Authentication runs before reading or processing the payload.

Set `canonicalBaseUrl` in `config/config.json` (including any installation
subpath), or set `MDS_BASE_URL` in the PHP environment. Forwarding fails closed
with HTTP 503 when this URL is missing or invalid. Request Host headers never
select the forwarding destination. The simulator sends the local webhook secret
only to this canonical webhook endpoint, not to additional allowlisted targets.

- Runs automatically on pushes to `development`.
- Can also be started manually via `Actions > Deploy to Netcup mds-git > Run workflow`.
- Installs Composer production dependencies in GitHub Actions before upload.
- Uses `tar`, `scp` and `ssh`; server-side `rsync` is not required.
- Only development can deploy. Before SSH, run regression tests, Composer audit,
  release allowlist and negative tests. The package excludes docs, tests, installer,
  simulator, local configuration, logs and OTA releases. New routes need explicit
  approval in tools/deployment/package.py. Never store custom files in managed
  directories app, bootstrap, vendor, tools, public or the retired docs tree.
- Stage in a unique private directory. Lint with server PHP and validate existing OTA
  files before switching. Restore previous trees on a handled switch error.
  Keep public/ota/bin releases and private var data separate. Runtime directories
  use 0700 and secrets use 0600. Static releases are public, not a secret store.

Local release check after installing production dependencies (no SSH):

```sh
release=$(mktemp -d)
python3 tools/deployment/package.py "$release/release.tar.gz"
python3 -B tests/DeploymentTest.py "$release/release.tar.gz"
```
