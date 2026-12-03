#!/usr/bin/env bash
# Backup do banco do app-casal em backups/app-casal-AAAA-MM-DD.dump (guarda os 30 últimos).
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; . ./.env; set +a
mkdir -p backups
arq="backups/app-casal-$(date +%F).dump"
[ -e "$arq" ] && arq="backups/app-casal-$(date +%F-%H%M).dump"
[ -e "$arq" ] && arq="backups/app-casal-$(date +%F-%H%M%S).dump"
if ! docker compose exec -T db pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB" > "$arq"; then
  rm -f "$arq"; echo "Falha no backup." >&2; exit 1
fi
[ -s "$arq" ] || { rm -f "$arq"; echo "Backup vazio." >&2; exit 1; }
ls -1t backups/app-casal-*.dump | tail -n +31 | xargs -r rm --
echo "Backup salvo em $arq"
