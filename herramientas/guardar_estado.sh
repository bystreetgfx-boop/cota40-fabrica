#!/usr/bin/env bash
# Guarda el estado (historial, base de datos, registros) en el repositorio. Uso: TAREA=... bash herramientas/guardar_estado.sh
git config user.name "cota40-bot"
git config user.email "cota40-bot@users.noreply.github.com"
for r in trabajo/*.json trabajo/auto datos/bunker.db logs/*.log; do [ -e "$r" ] && git add -A "$r"; done
git commit -m "estado: $TAREA $(date +%F_%H%M)" || echo "sin cambios"
# reintenta y, si no logra guardar, la ejecución sale en ROJO. En el rebase gana lo que acaba de hacer el bot.
ok=0
for i in 1 2 3 4 5; do
  if git pull --rebase -X theirs && git push; then ok=1; break; fi
  git rebase --abort 2>/dev/null || true
  sleep $((i * 10))
done
[ "$ok" = 1 ] || { echo "::error::No se pudo guardar el estado en el repositorio"; exit 1; }
