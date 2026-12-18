#!/usr/bin/env bash
# ./start.sh ishga tushirgan jarayonlarni to'xtatadi (faqat logs/*.pid dagilarni).
cd "$(dirname "$0")" || exit 1
# Jarayon va uning barcha avlodlarini to'xtatadi (npm -> sh -> node zanjiri uchun)
kill_tree() {
  for child in $(pgrep -P "$1" 2>/dev/null); do kill_tree "$child"; done
  kill -TERM "$1" 2>/dev/null
}
for name in frontend bot backend; do
  pidfile="logs/$name.pid"
  [ -f "$pidfile" ] || continue
  pid=$(cat "$pidfile")
  if kill -0 "$pid" 2>/dev/null; then
    kill_tree "$pid" && echo "✓ $name to'xtatildi (PID $pid)"
  else echo "• $name allaqachon to'xtagan"; fi
  rm -f "$pidfile"
done
