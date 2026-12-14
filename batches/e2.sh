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

BH=https://wwwstg.kics.go.kr
LIM=1500
echo "===== STG(1) root + app endpoints ====="
dump "STG-root" "$BH/"
dump "STG-adchk" "$BH/adchk"
dump "STG-admin-token" "$BH/pub-api/admin-token"
dump "STG-checkUserInfo" "$BH/api/pp/mbr/mbra/ppaa010/checkUserInfo"
dump "STG-serverTime" "$BH/websquare/serverTime.wq"
dump "STG-3k4B" "$BH/3k4B"
echo "TOTAL_REQ=$REQN"
echo "__BATCH_DONE__"
