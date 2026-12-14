#!/usr/bin/env python3
"""Build GHA probe batches for i1218 (dev/stage 비운영 환경 노출 점검)."""
import base64, json, os

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

HEADER = '''#!/usr/bin/env bash
set +e
UA='%s'
REQN=0
dump(){ lbl="$1"; shift
  echo "########## $lbl ##########"
  echo "--- CMD: curl -sS -A UA -k --max-time 25 ${*}"
  curl -sS -m 25 -A "$UA" -k -D - "$@" 2>&1 | tr -d '\\r' | head -c ${LIM:-1500}
  echo ""
  REQN=$((REQN+1)); sleep 0.5
}
''' % UA

FOOT = '\necho "TOTAL_REQ=$REQN"\necho "__BATCH_DONE__"\n'

DNS = r'''
echo "===== DNS: wwwdev/wwwstg A,CNAME (runner-local resolvers) ====="
for h in wwwdev.kics.go.kr wwwstg.kics.go.kr www.kics.go.kr; do
  echo "--- host=$h"
  (getent ahostsv4 "$h" 2>&1 | head -5) || echo "getent-none"
  echo "--- A via 1.1.1.1 DoH"; curl -sS -m 10 -H 'accept: application/dns-json' "https://1.1.1.1/dns-query?name=$h&type=A" 2>&1 | head -c 700; echo ""
  echo "--- CNAME via 1.1.1.1 DoH"; curl -sS -m 10 -H 'accept: application/dns-json' "https://1.1.1.1/dns-query?name=$h&type=CNAME" 2>&1 | head -c 700; echo ""
  echo "--- AAAA via 8.8.8.8 DoH"; curl -sS -m 10 -H 'accept: application/dns-json' "https://8.8.8.8/dns-query?name=$h&type=AAAA" 2>&1 | head -c 500; echo ""
  sleep 0.4
done
echo "===== TCP reach 443/80 ====="
for h in wwwdev.kics.go.kr wwwstg.kics.go.kr; do
  for p in 443 80; do
    ip=$(curl -sS -m 10 -H 'accept: application/dns-json' "https://1.1.1.1/dns-query?name=$h&type=A" 2>/dev/null | python3 -c 'import sys,json;d=json.load(sys.stdin);print(",".join(a["data"] for a in d.get("Answer",[]) if a.get("type")==1))' 2>/dev/null)
    echo "--- $h:$p ip=$ip"
    curl -sS -o /dev/null -m 10 -w "connect=%{http_code} remote=%{remote_ip} time=%{time_total}\n" "https://$h:$p/" 2>&1 | tail -2
  done
done
'''

def mk(name, script):
    batches[name] = script

batches = {}

# ---------- batch d: DNS + reachability gate (dev/stage only) ----------
batches['d1'] = HEADER + DNS + FOOT

# ---------- batch 1: dev host (wwwdev) <=10 req ----------
L = [HEADER, 'BH=https://wwwdev.kics.go.kr', 'LIM=1500',
     'echo "===== DEV(1) root + app endpoints ====="']
L.append('dump "DEV-root" "$BH/"')
L.append('dump "DEV-adchk" "$BH/adchk"')
L.append('dump "DEV-admin-token" "$BH/pub-api/admin-token"')
L.append('dump "DEV-checkUserInfo" "$BH/api/pp/mbr/mbra/ppaa010/checkUserInfo"')
L.append('dump "DEV-serverTime" "$BH/websquare/serverTime.wq"')
L.append('dump "DEV-3k4B" "$BH/3k4B"')
batches['e1'] = '\n'.join(L) + FOOT

# ---------- batch 2: stage host (wwwstg) <=10 req ----------
L = [HEADER, 'BH=https://wwwstg.kics.go.kr', 'LIM=1500',
     'echo "===== STG(1) root + app endpoints ====="']
L.append('dump "STG-root" "$BH/"')
L.append('dump "STG-adchk" "$BH/adchk"')
L.append('dump "STG-admin-token" "$BH/pub-api/admin-token"')
L.append('dump "STG-checkUserInfo" "$BH/api/pp/mbr/mbra/ppaa010/checkUserInfo"')
L.append('dump "STG-serverTime" "$BH/websquare/serverTime.wq"')
L.append('dump "STG-3k4B" "$BH/3k4B"')
batches['e2'] = '\n'.join(L) + FOOT

os.makedirs('batches', exist_ok=True)
os.makedirs('wf', exist_ok=True)
manifest = {}
for k, v in batches.items():
    b64 = base64.b64encode(v.encode()).decode()
    open(os.path.join('batches', k + '.sh'), 'w').write(v)
    yml = '''name: %s
on:
  workflow_dispatch:
  push:
jobs:
  p:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4
      - name: run%s
        env:
          PB64: "%s"
        run: |
          set +e
          echo "$PB64" | base64 -d > p.sh
          chmod +x p.sh
          bash p.sh
''' % (k, k, b64)
    open(os.path.join('wf', k + '.yml'), 'w').write(yml)
    manifest[k] = {'reqs': v.count('dump "') + v.count('curl -sS'), 'b64len': len(b64)}
json.dump(manifest, open('batches/manifest.json', 'w'), indent=1)
print(json.dumps(manifest))
