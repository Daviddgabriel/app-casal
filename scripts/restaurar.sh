#!/usr/bin/env bash
# Restaura um backup por cima do banco atual: ./scripts/restaurar.sh backups/app-casal-AAAA-MM-DD.dump
set -euo pipefail
cd "$(dirname "$0")/.."
arq="${1:-}"
[ -f "$arq" ] || { echo "Uso: $0 <arquivo.dump> (arquivo não encontrado)" >&2; exit 1; }
exec 3< "$arq" 4< "$arq"  # abertos já: a rotação do backup de segurança não pode apagar o arquivo daqui
docker compose exec -T db pg_restore -l <&3 > /dev/null 2>&1 || { echo "O arquivo não é um backup válido; nada foi alterado." >&2; exit 1; }
echo "Isto SUBSTITUI os dados atuais pelos de $arq."
read -r -p 'Digite RESTAURAR para continuar: ' r
[ "$r" = "RESTAURAR" ] || { echo "Cancelado." >&2; exit 1; }
echo "Backup de segurança antes de restaurar..."
./scripts/backup.sh || { echo "Backup de segurança falhou; nada foi restaurado." >&2; exit 1; }
docker compose exec -T db sh -c 'pg_restore --clean --if-exists --no-owner --single-transaction --exit-on-error -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <&4
fotos="${arq%.dump}-fotos.tar.gz"
if [ -f "$fotos" ]; then rm -rf media.antiga && { [ ! -d media ] || mv media media.antiga; } && tar -xzf "$fotos" && rm -rf media.antiga && echo "Fotos restauradas de $fotos."
else echo "Aviso: não há $fotos; as fotos atuais foram mantidas." >&2; fi
echo "Restaurado."
