# syntax=docker/dockerfile:1
# Multi-stage: build admin frontend, then serve with Caddy
# Build context must be repo root so both admin/ and front/ are available.
# sudo docker compose build capy-front  (from repo root)
# Requires BuildKit (default on modern Docker) for the pnpm store cache mount.

# -----------------------------------------------------------------------------
# Stage 1: build admin SvelteKit app
# -----------------------------------------------------------------------------
FROM node:26-alpine3.24 AS builder

WORKDIR /app

# node:alpine no longer ships corepack on PATH; install it then activate pnpm
RUN npm install -g corepack \
    && corepack enable \
    && corepack prepare pnpm@12.30.1 --activate

# Manifests only — keep this layer cached unless deps change
COPY admin/package.json admin/pnpm-lock.yaml admin/pnpm-workspace.yaml admin/.npmrc ./

RUN --mount=type=cache,id=capy-pnpm-store,target=/pnpm/store \
    pnpm config set store-dir /pnpm/store \
    && pnpm install --frozen-lockfile

# App source (any change here skips reinstall when lockfile is unchanged)
COPY admin/ ./

# Build-time API URL (Vite embeds this)
ARG VITE_API_URL=http://api.localhost/
ENV VITE_API_URL=${VITE_API_URL}

RUN pnpm build

# -----------------------------------------------------------------------------
# Stage 2: runtime with Caddy (alpine:3.24, same as core)
# -----------------------------------------------------------------------------
FROM alpine:3.24

RUN apk add --no-cache caddy

RUN mkdir -p /var/capy/admin/
RUN mkdir -p /etc/caddy/conf.d/
RUN mkdir -p /etc/letsencrypt/live/

# Copy Caddy config and static resources from front/system
COPY front/system/ /

# Copy built admin app
COPY --from=builder /app/build/ /var/capy/admin/

RUN chown -R caddy:www-data /var/capy/admin/ /var/capy/blocked/

EXPOSE 80/tcp
EXPOSE 443/tcp

CMD ["/usr/sbin/caddy", "run", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"]
