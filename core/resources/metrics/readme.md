# DNS metrics collector

Lightweight Go TCP collector for PowerDNS protobuf DNS messages. Writes into
the shared SQLite `metric` table (same DB as the API / Lua filter).

## Contract with `capy.lua`

Lua signals decisions with **protobuf policy tags** only (`dq:addPolicyTag`).
It does **not** set `appliedPolicy` (RPZ object) — that breaks self-built
sinkhole answers in the Recursor.

| Tag | Meaning |
| --- | --- |
| `capy-blocked` | Domain sinkhole |
| `<category.name>` | Optional category (e.g. `ads`) |

Non-allowlisted clients are dropped by **dnsdist ACL** before the Recursor, so
they never appear in protobuf metrics (there is no `capy-deny` tag).

The collector sets `blocked=true` when tags include a reserved `capy-*` tag,
stores that name in `applied_policy`, and maps the first remaining tag that
matches a `category` row to `category_id`.

Recursor must log **responses** (`logResponses: true`); the collector persists
only `DNSResponseType` messages so query+response pairs are not double-counted.

## Setup

```bash
# protobuf codegen (optional; pb/ is committed)
./generate.sh

go mod tidy
go build -o collector ./cmd/collector/
```

### Cross-compile for Docker

```bash
GOOS=linux GOARCH=amd64 go build -o collector-linux-amd64 ./cmd/collector/
GOOS=linux GOARCH=arm64 go build -o collector-linux-arm64 ./cmd/collector/
```

## CLI

```bash
collector help
collector version
collector selftest

# Production (supervisord)
collector listen --sink sqlite

# Debug / dry-run
collector listen --sink text,json --dry-run --debug
collector listen --listen 127.0.0.1:6000 --db-path=/var/capy/database/database.db

# Retention (CLI only)
collector cleanup --days 30
collector cleanup --days 7 --dry-run
```

## Retention and disk space

Old metrics can be deleted from:

- **Admin portal** — Configuration → Clean Metrics (calls `DELETE /metrics/clean/?before_date=…`)
- **Collector CLI** — `collector cleanup --days N` (same idea: `DELETE` rows older than the cutoff)

Both paths only **delete rows**. With SQLite in **WAL** mode they do **not**:

- shrink `database.db`
- shrink or truncate `database.db-wal`
- return freed pages to the filesystem

Deleted pages become free space **inside** the main file (reusable for new inserts). The WAL grows with ongoing collector writes until a checkpoint. So after a large clean, **Database Size** in the portal can still look large (logical size ≈ main file; total includes WAL + SHM). That is expected and not a correctness bug; it is a disk/ops concern on a small VPS.

### Reclaim disk space after cleaning

Run a WAL checkpoint + `VACUUM` **on the VPS host** (not inside Docker). The `capy-api` image does not ship `sqlite3` (`exec: "sqlite3": executable file not found in $PATH`).

From the repo root, use `sudo` — the DB is typically owned by root from the containers, so an unprivileged `sqlite3` hits *attempt to write a readonly database (8)*:

```bash
# From ~/capy-privacy (or wherever the compose project lives)
sudo sqlite3 ./deploy/database/database.db \
  "PRAGMA wal_checkpoint(TRUNCATE); VACUUM;"
```

A successful checkpoint prints something like `0|0|0`. Then refresh Database Size in the portal — main file and WAL should drop if most of the file was free pages / uncheckpointed WAL.

Notes:

- Install the CLI on the host if needed: `sudo apt install sqlite3`.
- `VACUUM` rewrites the DB and can briefly need extra disk (about the size of the DB) and lock writers; prefer a quiet window.
- Path is the compose bind-mount (`deploy/database/` → `/var/capy/database/` in containers). Do not run this against a copy; use the live file.
- The portal Clean Metrics action does **not** run this automatically today.

### `listen` flags

| Flag | Default | Description |
| --- | --- | --- |
| `--listen` | `127.0.0.1:6000` | TCP bind address (loopback; recursor on same host) |
| `--db-path` | `/var/capy/database/database.db` | SQLite path |
| `--sink` | `sqlite` | Comma list: `sqlite`, `json`, `text` |
| `--dry-run` | false | Skip SQLite writes |
| `--buffer-size` | 10000 | Per-sink channel buffer |
| `--batch-size` | 500 | SQLite multi-row INSERT size |
| `--flush-interval` | 5s | Max time before flush |
| `--filter-localhost` | true | Drop From=127.0.0.1 |
| `--stats-interval` | 1m | Counter log line (`0` disables) |
| `--debug` | false | Verbose I/O logging |

## Design notes

- Bounded buffers; drops + counters when full (never blocks PDNS forever).
- Single SQLite writer goroutine, WAL, batched inserts.
- Category name→id cache refreshed on TTL / miss.
- Adds `applied_policy` column on first SQLite open if the API has not migrated yet.
