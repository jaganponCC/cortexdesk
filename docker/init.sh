#!/bin/bash
set -e

BENCH_VOLUME="/home/frappe/bench-volume"
BENCH_DIR="/home/frappe/bench-volume/frappe-bench"
SRC_DIR="/mnt/cc-tickets-src"
cd /home/frappe

# Legacy scripts expect this path.
setup_bench_symlink() {
    ln -sfn "$BENCH_DIR" /home/frappe/frappe-bench
}

ensure_bench_volume_permissions() {
    mkdir -p "$BENCH_VOLUME"
    if [ ! -w "$BENCH_VOLUME" ]; then
        sudo chown -R frappe:frappe "$BENCH_VOLUME"
    fi
}

ensure_bench_volume_permissions

repair_bench_if_corrupt() {
    if [ ! -d "$BENCH_VOLUME" ]; then
        mkdir -p "$BENCH_VOLUME"
        return 0
    fi
    if [ -d "$BENCH_DIR/apps/frappe" ] && [ -f "$BENCH_DIR/sites/common_site_config.json" ]; then
        setup_bench_symlink
        return 0
    fi
    echo "WARN: Corrupt or partial bench at $BENCH_DIR — clearing for clean init..."
    rm -rf "$BENCH_DIR" 2>/dev/null || true
    find "$BENCH_VOLUME" -mindepth 1 -maxdepth 1 -exec rm -rf {} + 2>/dev/null || true
}

overlay_local_source() {
    if [ ! -d "$SRC_DIR/helpdesk" ]; then
        return 0
    fi
    echo "Overlaying local source (helpdesk + desk, excluding .git)..."
    if command -v rsync >/dev/null 2>&1; then
        rsync -a \
            --exclude '.git' \
            --exclude 'node_modules' \
            --exclude 'desk/node_modules' \
            --exclude 'ticket-hub/node_modules' \
            --exclude 'helpdesk/public/ticket_hub' \
            --exclude '.venv' \
            "$SRC_DIR/" "$BENCH_DIR/apps/helpdesk/" || echo "WARN: rsync overlay partial/failed"
    else
        (cd "$SRC_DIR" && tar \
            --exclude=.git \
            --exclude=node_modules \
            --exclude=desk/node_modules \
            --exclude=ticket-hub/node_modules \
            --exclude=helpdesk/public/ticket_hub \
            -cf - .) \
            | (cd "$BENCH_DIR/apps/helpdesk" && tar xf -) \
            || echo "WARN: tar overlay partial/failed"
    fi
}

build_ticket_hub() {
    if [ ! -d "$BENCH_DIR/apps/helpdesk/ticket-hub" ] && [ -d "$SRC_DIR/ticket-hub" ]; then
        echo "Syncing ticket-hub source..."
        rm -rf "$BENCH_DIR/apps/helpdesk/ticket-hub"
        cp -a "$SRC_DIR/ticket-hub" "$BENCH_DIR/apps/helpdesk/ticket-hub"
        rm -rf "$BENCH_DIR/apps/helpdesk/ticket-hub/node_modules"
    fi
    if [ ! -f "$BENCH_DIR/apps/helpdesk/ticket-hub/package.json" ]; then
        echo "WARN: ticket-hub source missing — skipping TicketFlow build"
        return 0
    fi
    echo "Building TicketFlow (ticket-hub)..."
    cd "$BENCH_DIR/apps/helpdesk/ticket-hub"
    if command -v yarn >/dev/null 2>&1; then
        yarn install --frozen-lockfile 2>/dev/null || yarn install
        yarn build
    else
        npm install
        npm run build
    fi
    if [ ! -f "$BENCH_DIR/apps/helpdesk/helpdesk/public/ticket_hub/hub-manifest.json" ]; then
        echo "WARN: ticket-hub build did not produce hub-manifest.json"
    fi
}

install_telephony_app() {
    cd "$BENCH_DIR"
    if [ ! -d "apps/telephony/telephony" ]; then
        echo "Fetching telephony..."
        bench get-app telephony
    fi
}

install_helpdesk_app() {
    cd "$BENCH_DIR"
    if [ ! -d "apps/helpdesk/helpdesk" ]; then
        echo "Fetching helpdesk from GitHub..."
        bench get-app helpdesk --branch main
    fi
    overlay_local_source
    ./env/bin/pip install -q -e apps/helpdesk
}

ensure_site() {
    cd "$BENCH_DIR"
    install_telephony_app
    if ! bench --site helpdesk.localhost list-apps 2>/dev/null | grep -q telephony; then
        bench --site helpdesk.localhost install-app telephony
    fi
    if ! bench --site helpdesk.localhost list-apps 2>/dev/null | grep -q helpdesk; then
        bench --site helpdesk.localhost install-app helpdesk
    fi
}

repair_bench_if_corrupt

if [ -d "$BENCH_DIR/apps/frappe" ]; then
    echo "Bench exists — syncing app and starting server..."
    cd "$BENCH_DIR"
    bench set-mariadb-host mariadb
    bench set-redis-cache-host redis://redis:6379
    bench set-redis-queue-host redis://redis:6379
    bench set-redis-socketio-host redis://redis:6379
    sed -i '/redis/d' ./Procfile 2>/dev/null || true
    sed -i '/watch/d' ./Procfile 2>/dev/null || true
    install_telephony_app
    install_helpdesk_app
    SKIP_DESK_BUILD="${SKIP_DESK_BUILD:-1}"
    if [ ! -f "$BENCH_DIR/apps/helpdesk/helpdesk/public/ticket_hub/hub-manifest.json" ]; then
        build_ticket_hub
    else
        echo "TicketFlow bundle present — skip ticket-hub build (set FORCE_REBUILD=1 to rebuild)"
    fi
    if [ "${FORCE_REBUILD:-0}" = "1" ]; then
        build_ticket_hub
    fi
    if [ "$SKIP_DESK_BUILD" != "1" ] && [ -d "apps/helpdesk/desk" ]; then
        echo "Building helpdesk desk assets..."
        (cd apps/helpdesk/desk && yarn install --frozen-lockfile 2>/dev/null || yarn install && yarn build) \
            || echo "WARN: desk yarn build failed"
    else
        echo "Skipping desk yarn build (SKIP_DESK_BUILD=$SKIP_DESK_BUILD)"
    fi
    bench build --app helpdesk || echo "WARN: bench build failed"
    bench --site helpdesk.localhost set-config workspace_host_suffix cortexdesk.localhost 2>/dev/null || true
bench --site helpdesk.localhost execute helpdesk.setup.ensure_cortexdesk_hosts.execute 2>/dev/null || true
bench --site helpdesk.localhost clear-cache 2>/dev/null || true
    if [ ! -d "sites/helpdesk.localhost" ]; then
        bench new-site helpdesk.localhost \
            --force \
            --mariadb-root-password 123 \
            --admin-password admin \
            --no-mariadb-socket
        bench --site helpdesk.localhost install-app telephony
        bench --site helpdesk.localhost install-app helpdesk
        bench --site helpdesk.localhost set-config developer_mode 1
        bench use helpdesk.localhost
    else
        ensure_site
        bench use helpdesk.localhost 2>/dev/null || true
    fi
    setup_bench_symlink
    exec bench start
fi

echo "Creating new bench (first run — may take 10–15 minutes)..."
mkdir -p "$BENCH_VOLUME"
if [ ! -d "$BENCH_DIR/apps/frappe" ]; then
    cd "$BENCH_VOLUME"
    bench init --skip-redis-config-generation frappe-bench --version version-15
fi
cd "$BENCH_DIR"
setup_bench_symlink

bench set-mariadb-host mariadb
bench set-redis-cache-host redis://redis:6379
bench set-redis-queue-host redis://redis:6379
bench set-redis-socketio-host redis://redis:6379
sed -i '/redis/d' ./Procfile
sed -i '/watch/d' ./Procfile

bench get-app telephony
install_helpdesk_app
bench build --app helpdesk || echo "WARN: asset build failed — desk may need yarn build on host"

bench new-site helpdesk.localhost \
    --force \
    --mariadb-root-password 123 \
    --admin-password admin \
    --no-mariadb-socket

bench --site helpdesk.localhost install-app telephony
bench --site helpdesk.localhost install-app helpdesk
bench --site helpdesk.localhost set-config developer_mode 1
bench --site helpdesk.localhost set-config mute_emails 1
bench --site helpdesk.localhost set-config server_script_enabled 1
bench --site helpdesk.localhost set-config workspace_host_suffix cortexdesk.localhost
bench --site helpdesk.localhost execute helpdesk.setup.ensure_cortexdesk_hosts.execute 2>/dev/null || true
bench --site helpdesk.localhost clear-cache
bench use helpdesk.localhost

exec bench start
