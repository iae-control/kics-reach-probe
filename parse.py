#!/usr/bin/env python3
import re, sys, hashlib, json

def parse(path):
    lines=[]
    for l in open(path, errors='replace').read().split('\n'):
        if l.startswith('##[') or re.match(r'^\x1b\[', l): pass
        elif l.startswith(('shell:','env:')): pass
        else: lines.append(l)
    blocks={}; order=[]
    cur=None; pre=[]; inrun=False
    for l in lines:
        if l.startswith('##########'):
            cur=l.strip('# ').strip(); blocks[cur]=list(pre); order.append(cur); pre=[]; inrun=True
        elif cur is None:
            pre.append(l)
        else:
            blocks[cur].append(l)
            if l.startswith('TOTAL_REQ='): inrun=False
    out=[]
    for k in order:
        body='\n'.join(blocks[k])
        code=re.search(r'^HTTP/[\d.]+ (\d+)', body, re.M)
        loc=re.search(r'^[Ll]ocation: (.*)$', body, re.M)
        sig=re.search(r'Signature ID : (\d+)', body)
        waf = 'WEB Firewall Error Page' in body
        # body = part after first blank line of header block
        parts=body.split('\n\n',1)
        bdy = parts[1] if len(parts)>1 else ''
        bdy=re.sub(r'^curl: \(\d+\).*$\n?','',bdy,flags=re.M)
        bdy=re.sub(r'^tr: write error.*$\n?','',bdy,flags=re.M)
        ref = 'PROBEK' in bdy
        out.append(dict(label=k, code=code.group(1) if code else '?',
                        loc=loc.group(1).strip() if loc else '-',
                        len=len(bdy.encode()), sha=hashlib.sha256(bdy.encode()).hexdigest()[:8],
                        waf=waf, sig=sig.group(1) if sig else '-', refl=ref, body=bdy))
    return out

if __name__=='__main__':
    rows=parse(sys.argv[1])
    for r in rows:
        print('%-34s %-4s waf=%-5s sig=%-9s refl=%-5s len=%-6d sha=%s loc=%s' % (
            r['label'], r['code'], r['waf'], r['sig'], r['refl'], r['len'], r['sha'], r['loc'][:70]))
    json.dump(rows, open(sys.argv[1]+'.json','w'), ensure_ascii=False)
