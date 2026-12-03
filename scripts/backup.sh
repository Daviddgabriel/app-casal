#!/usr/bin/env bash
# Backup do banco do app-casal em backups/app-casal-AAAA-MM-DD.dump e das fotos em …-fotos.tar.gz (guarda os 30 últimos).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p backups
arq="backups/app-casal-$(date +%F).dump"
[ -e "$arq" ] && arq="backups/app-casal-$(date +%F-%H%M).dump"
[ -e "$arq" ] && arq="backups/app-casal-$(date +%F-%H%M%S).dump"
if ! docker compose exec -T db sh -c 'pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB"' > "$arq"; then
  rm -f "$arq"; echo "Falha no backup." >&2; exit 1
fi
[ -s "$arq" ] || { rm -f "$arq"; echo "Backup vazio." >&2; exit 1; }
fotos="${arq%.dump}-fotos.tar.gz"
if [ -d media ]; then tar -czf "$fotos" media || { rm -f "$fotos"; echo "Falha no backup das fotos." >&2; exit 1; }; else fotos=""; fi
ls -1t backups/app-casal-*.dump | tail -n +31 | xargs -r rm --
ls -1t backups/app-casal-*-fotos.tar.gz 2>/dev/null | tail -n +31 | xargs -r rm --
echo "Backup salvo em $arq${fotos:+ (fotos em $fotos)}"
