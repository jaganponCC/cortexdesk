# Docker — production quick reference

Full architecture and workflows: [docs/production-setup-guide.md](../docs/production-setup-guide.md) · [docs/production-deployment.md](../docs/production-deployment.md)  
Local dev: [docs/local-docker.md](../docs/local-docker.md) · Local→prod parity: [docs/production-setup-guide.md](../docs/production-setup-guide.md)

## Servers

| Server | IP | Role |
|--------|-----|------|
| Public Apache | `59.92.225.218` | SSL + reverse proxy |
| Docker host | `100.117.204.91` | This stack (`:8881` nginx, `:9000` Socket.IO) |

## First-time setup

```bash
cp docker/.env.production.template docker/.env.production
# Edit passwords and SITE_NAME

bash docker/scripts/create-site.sh   # if no site exists yet
bash docker/scripts/full-deploy.sh
```

## Deploy after code changes

**Local → production parity (recommended):**

```bash
git pull && bash docker/scripts/sync-local-to-production.sh
```

Build + migrate only:

```bash
bash docker/scripts/full-deploy.sh
```

Migrate-only / no rebuild:

```bash
SKIP_BUILD=1 bash docker/scripts/sync-local-to-production.sh
```

## Apache (public server `59.92.225.218`)

```bash
sudo cp docker/apache/tickets.cortexcraft.com.conf /etc/apache2/sites-enabled/
sudo cp docker/apache/tickets.cortexcraft.com-le-ssl.conf /etc/apache2/sites-enabled/
sudo a2enmod proxy proxy_http proxy_wstunnel ssl headers rewrite
sudo apachectl configtest && sudo systemctl reload apache2
```

Update `100.117.204.91` in the SSL vhost if the Docker host IP changes.

## Useful commands

```bash
COMPOSE="docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production --project-name cc-tickets-prod"

$COMPOSE ps
$COMPOSE logs -f backend websocket
$COMPOSE exec backend bench --site tickets.cortexcraft.com migrate
$COMPOSE exec backend bench --site tickets.cortexcraft.com console
```

## Local development (not production)

```bash
cd docker && docker compose up -d    # docker-compose.yml + init.sh
```
