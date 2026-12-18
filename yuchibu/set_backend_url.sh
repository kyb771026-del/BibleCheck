#!/bin/sh
# 사용법: ./set_backend_url.sh https://script.google.com/macros/s/XXXX/exec
set -e
URL="$1"
[ -n "$URL" ] || { echo "웹 앱 URL(.../exec)을 인자로 주세요"; exit 1; }
cd "$(dirname "$0")/.."
python3 - "$URL" <<'PY'
import sys, re
url = sys.argv[1]
p = 'yuchibu/index.html'
s = open(p, encoding='utf-8').read()
s2 = re.sub(r"var BACKEND_URL='[^']*';", "var BACKEND_URL='%s';" % url, s, count=1)
open(p, 'w', encoding='utf-8').write(s2)
print('BACKEND_URL =', url)
PY
git add yuchibu/index.html
git -c user.email=kyb771026@users.noreply.github.com -c user.name=kyb771026-del \
  commit -m "유치부 일지: 서버(Apps Script 웹 앱) 주소 연결"
git push origin main
sleep 30
gh run list -R kyb771026-del/BibleCheck --limit 1
