# Production Deployment Guide

This covers taking MaintenAI Pro from `docker compose up` on a laptop to a real production deployment on your own server(s). It assumes a single-host Docker Compose deployment (the common case for a mid-size operations team); if you're deploying to Kubernetes/ECS, the container images and env var contract are the same, but the orchestration below doesn't apply directly.

## 1. Provision a server

A reasonable starting point for a small-to-mid fleet: 4 vCPU / 8GB RAM / 80GB SSD, Ubuntu 22.04 LTS, Docker + Docker Compose v2 installed. Scale up before you scale out — this stack comfortably handles a single larger VM for most deployments; only split services onto separate hosts once you have a concrete bottleneck (see "Scaling" below).

## 2. DNS and TLS

Point an A record at your server, then issue a certificate:

```bash
mkdir -p nginx/certs
docker run -it --rm -v $(pwd)/nginx/certs:/etc/letsencrypt -v certbot_webroot:/var/www/certbot \
  certbot/certbot certonly --webroot -w /var/www/certbot -d your-domain.example
```

Edit `nginx/nginx.prod.conf` and replace `YOUR_DOMAIN` in the two `ssl_certificate*` lines and `server_name _` with your actual domain. The `certbot` service in `docker-compose.prod.yml` handles automatic renewal every 12 hours once running.

## 3. Secrets

Never commit a populated `.env`. On the server:

```bash
cp .env.example .env
openssl rand -hex 32   # → SECRET_KEY
```

Fill in `ANTHROPIC_API_KEY`, `VOYAGE_API_KEY`, `POSTGRES_PASSWORD` (change from the default), and any notification credentials you're using. For anything beyond a single-server deployment, move these into a real secrets manager (AWS Secrets Manager, Doppler, Vault) and inject them as environment variables at container start rather than a file on disk.

## 4. Deploy

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
docker compose exec backend alembic upgrade head
```

`docker-compose.prod.yml` (see file for full diff from dev): drops source bind-mounts so containers run from what's actually in the built image, runs the API under gunicorn with 4 uvicorn workers instead of a single `--reload` process, adds resource limits, and switches Nginx to the TLS-terminating config.

## 5. Zero-downtime deploys

For a single-host setup, the pragmatic approach is:

```bash
git pull
docker compose -f docker-compose.yml -f docker-compose.prod.yml build backend frontend
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --no-deps backend frontend
docker compose exec backend alembic upgrade head
```

`--no-deps` rebuilds and restarts only the changed services; Nginx keeps serving from the old container until the new one passes its healthcheck and Docker swaps it in, so there's a sub-second gap rather than a multi-second one. For true zero-downtime at higher traffic, run 2+ backend replicas behind Nginx's upstream block and roll them one at a time — the app is stateless (JWT auth, no server-side sessions) so this works without extra coordination.

## 6. Backups

- **Postgres**: schedule `pg_dump` (or your cloud provider's managed backup) at minimum daily; test the restore path before you need it, not after.
- **Qdrant**: back up the `qdrant_data` volume, or re-index from source documents if you're comfortable with the (slower) recovery path.
- **Uploads**: the `uploads` volume holds original documents and generated reports — back it up alongside Postgres, since `documents.storage_path` rows reference it directly.

## 7. Monitoring

Nothing is wired up out of the box beyond `GET /health`. A reasonable minimum for production:

- Point your load balancer / uptime checker at `GET /health`.
- Ship container logs (`docker compose logs -f`) to a log aggregator — CloudWatch, Loki, or even just `journald` with retention configured.
- Watch `celery_worker`/`celery_beat` logs specifically; a stuck worker silently stops document indexing, health score recomputes, and notifications without any user-facing error.
- If you outgrow "check the logs," Prometheus + Grafana is a natural next step (FastAPI has a `prometheus-fastapi-instrumentator` package that's a clean drop-in) — not included here to avoid adding operational surface area nobody's asked for yet.

## 8. Scaling

Rough order of what to scale first as load grows:
1. **`backend` replicas** — stateless, scales horizontally trivially behind Nginx.
2. **`celery_worker` replicas** — same; add more if document indexing or report generation queues are backing up (`docker compose logs celery_worker` will show task pickup latency).
3. **Postgres** — move to a managed instance (RDS, Cloud SQL) before you need read replicas; this is the one component that's genuinely harder to scale horizontally yourself.
4. **Qdrant** — supports clustering for larger document volumes; most single-org deployments won't need this for a long time.

## 9. Rolling back

Every deploy is a tagged image (`ghcr.io/<repo>-backend:vX.Y.Z`, built by the `publish-images` CI job on version tags). To roll back, redeploy the previous tag:

```bash
BACKEND_IMAGE=ghcr.io/<repo>-backend:v1.2.2 docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d backend
```

Database migrations are the one thing that doesn't automatically roll back — if a release included a migration, check whether `alembic downgrade` is safe before rolling the app back, or whether the migration was additive (safe) vs. destructive (needs care).
