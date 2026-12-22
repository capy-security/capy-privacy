---
name: update-dependencies
description: >-
  Update project dependencies with pnpm (admin) and uv (api). Use when the user
  asks to upgrade, update, or bump dependencies, lockfiles, or packages.
---

# Update dependencies

Scope by what the user asked for. Do both only when they say “all” / “everything”.

## Admin (pnpm)

From `admin/`:

```bash
cd admin && pnpm outdated          # see what’s behind
cd admin && pnpm update            # bump within ranges; refresh pnpm-lock.yaml
cd admin && pnpm update <pkg>      # one package
```

Do not use npm or yarn. Commit `package.json` and `pnpm-lock.yaml` together.

## API (uv)

From `api/`:

```bash
cd api && uv lock --upgrade        # bump all resolvable deps; refresh uv.lock
cd api && uv lock --upgrade-package <pkg>
cd api && uv sync                  # apply lock into the env
```

Prefer `uv lock --upgrade` over hand-editing versions. Commit `pyproject.toml` (if changed) and `uv.lock` together.

## After updating

- Spot-check: `cd admin && pnpm build` and/or `cd api && uv run pytest` when the change is broad or risky.
- Do not commit unless the user asks.
