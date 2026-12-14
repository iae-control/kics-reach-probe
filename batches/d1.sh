#!/usr/bin/env bash
set +e
UA='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
REQN=0
dump(){ lbl="$1"; shift
  echo "########## $lbl ##########"
  echo "--- CMD: curl -sS -A UA -k --max-time 25 ${*}"
  curl -sS -m 25 -A "$UA" -k -D - "$@" 2>&1 | tr -d '\r' | head -c ${LIM:-1500}
  echo ""
  REQN=$((REQN+1)); sleep 0.5
}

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

echo "TOTAL_REQ=$REQN"
echo "__BATCH_DONE__"
