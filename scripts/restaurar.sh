#!/usr/bin/env bash
# Restaura um backup por cima do banco atual: ./scripts/restaurar.sh backups/app-casal-AAAA-MM-DD.dump
set -euo pipefail
cd "$(dirname "$0")/.."
arq="${1:-}"
[ -f "$arq" ] || { echo "Uso: $0 <arquivo.dump> (arquivo não encontrado)" >&2; exit 1; }
set -a; . ./.env; set +a
echo "Isto SUBSTITUI os dados atuais pelos de $arq."
read -r -p 'Digite RESTAURAR para continuar: ' r
[ "$r" = "RESTAURAR" ] || { echo "Cancelado." >&2; exit 1; }
docker compose exec -T db pg_restore --clean --if-exists --no-owner -U "$POSTGRES_USER" -d "$POSTGRES_DB" < "$arq"
echo "Restaurado."
