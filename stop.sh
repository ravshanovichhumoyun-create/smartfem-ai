#!/usr/bin/env bash
# ./start.sh ishga tushirgan jarayonlarni to'xtatadi (faqat logs/*.pid dagilarni).
cd "$(dirname "$0")" || exit 1
for name in frontend bot backend; do
  pidfile="logs/$name.pid"
  [ -f "$pidfile" ] || continue
  pid=$(cat "$pidfile")
  if kill -0 "$pid" 2>/dev/null; then
    pkill -TERM -P "$pid" 2>/dev/null   # npm/uvicorn ning bola jarayonlari
    kill -TERM "$pid" 2>/dev/null && echo "✓ $name to'xtatildi (PID $pid)"
  else echo "• $name allaqachon to'xtagan"; fi
  rm -f "$pidfile"
done
