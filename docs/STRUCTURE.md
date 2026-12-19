# Project Structure

The project now separates public entrypoints from internal application code.

## Directories

- `bootstrap`
  - startup bootstrap shared by web and CLI entrypoints
- `config`
  - non-public configuration files
- `app/Application`
  - shared application logic and orchestration helpers
- `app/Bootstrap`
  - namespaced bootstrap and path helper classes
- `app/Domain`
  - board, sensor and user domain classes
- `app/Http`
  - page handlers in Pages, firmware delivery in Ota, APIs, ingest and webhooks
- `app/Infrastructure`
  - configuration, database access and logging
- `app/Support`
  - utilities and helper libraries
- `public`
  - the only document root. Production contains fixed PHP entrypoints and static assets.
  - install and tools/simulator are for local setup and development only
- `tools/deployment`
  - release packaging and Netcup installer, never delivered as web content
- `var/status`, `var/sessions`, `var/ota`
  - private runtime state, sessions, fallback firmware and OTA logs
- `var/log`
  - runtime-generated log files

## Runtime Layout

The application now runs only from `public/`. Legacy `src/` entrypoints and duplicate compatibility wrappers have been removed as part of the webroot migration.
