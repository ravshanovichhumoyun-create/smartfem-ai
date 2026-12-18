#!/usr/bin/env bash
# Hammasini bitta buyruq bilan ishga tushiradi: backend (8000), bot, frontend (5173). Loglar: logs/
# To'xtatish: ./stop.sh
cd "$(dirname "$0")" || exit 1
mkdir -p logs
LOGS=$PWD/logs

# Port band bo'lsa (masalan, qo'lda ishga tushirilgan) ikkinchi nusxa ochilmaydi
busy() { lsof -iTCP:"$1" -sTCP:LISTEN -t >/dev/null 2>&1; }

# $1 nom, $2 papka, qolganlari buyruq. PID logs/<nom>.pid ga yoziladi.
launch() {
  local name=$1 dir=$2; shift 2
  if [ -f "logs/$name.pid" ] && kill -0 "$(cat "logs/$name.pid")" 2>/dev/null; then
    echo "• $name allaqachon ishlayapti (PID $(cat "logs/$name.pid"))"; return
  fi
  # exec: PID aynan ishga tushgan jarayonniki bo'ladi (stop.sh to'g'ri to'xtatishi uchun)
  (cd "$dir" && exec nohup "$@" > "$LOGS/$name.log" 2>&1) &
  echo $! > "$LOGS/$name.pid"
  echo "✓ $name ishga tushdi (log: logs/$name.log)"
}

[ -f .env ] || { echo "✗ .env topilmadi. Avval: cp .env.example .env"; exit 1; }
[ -x backend/venv/bin/uvicorn ] || { echo "✗ backend/venv yo'q. README'dagi o'rnatish qadamlarini bajaring."; exit 1; }

if busy 8000; then echo "• backend: 8000-port band (allaqachon ishlayapti)"
else launch backend backend venv/bin/uvicorn app.main:app --port 8000; fi

if pgrep -fi "python main.py" >/dev/null && [ ! -f logs/bot.pid ]; then echo "• bot allaqachon ishlayapti"
elif [ -x bot/venv/bin/python ]; then launch bot bot venv/bin/python main.py
else echo "✗ bot/venv yo'q — bot o'tkazib yuborildi"; fi

if busy 5173; then echo "• frontend: 5173-port band (allaqachon ishlayapti)"
else
  [ -d frontend/node_modules ] || (cd frontend && npm install --silent)
  launch frontend frontend npm run dev -- --host 127.0.0.1 --port 5173
fi

# Backend tayyor bo'lguncha kutadi
for _ in $(seq 1 20); do
  curl -sf http://127.0.0.1:8000/docs >/dev/null 2>&1 && { echo "✓ backend javob beryapti"; break; }; sleep 1
done
echo; echo "Sayt:   http://localhost:5173"; echo "API:    http://127.0.0.1:8000/docs"; echo "To'xtatish: ./stop.sh"
