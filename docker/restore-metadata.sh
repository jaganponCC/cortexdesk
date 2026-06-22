#!/bin/bash
set -e
OLD_DB="_551f0b6df1ed790b"
BENCH=/home/frappe/bench-volume/frappe-bench
SITE="${SITE:-helpdesk.localhost}"
NEW_DB=$(python3 -c "import json; print(json.load(open('$BENCH/sites/$SITE/site_config.json'))['db_name'])")

echo ">>> Grant read access from $NEW_DB to old database $OLD_DB"
mysql -hmariadb -uroot -p123 -e "GRANT SELECT ON \`${OLD_DB}\`.* TO \`${NEW_DB}\`@'%'; FLUSH PRIVILEGES;"

echo ">>> Restore priorities and ticket types"
cp /mnt/cc-tickets-src/helpdesk/setup/restore_old_site_metadata.py \
  "$BENCH/apps/helpdesk/helpdesk/setup/restore_old_site_metadata.py"
cd "$BENCH"
bench --site "$SITE" execute helpdesk.setup.restore_old_site_metadata.execute

echo ">>> Done"
