#!/usr/bin/env python3
"""Small free-material client. No paid generation, package extraction or key export."""
import argparse, hashlib, json, os, re, sys, urllib.error, urllib.request
from pathlib import Path

ORIGIN='https://motiongit.com'

def inspect(data):
    texts=[];images=[]
    def walk(x):
        if isinstance(x,dict):
            if x.get('ty')==5:texts.append(str(x.get('nm','unnamed'))[:80])
            for v in x.values():walk(v)
        elif isinstance(x,list):
            for v in x:walk(v)
    walk(data)
    for a in data.get('assets',[]):
        if 'p' in a:
            images.append({'id':a.get('id'),'embedded':str(a['p']).startswith('data:'),'external':not str(a['p']).startswith('data:')})
    fps=data.get('fr',0)
    return {'width':data.get('w'),'height':data.get('h'),'fps':fps,
            'duration_s':(data.get('op',0)-data.get('ip',0))/fps if fps else None,
            'text_layer_count':len(texts),'text_layer_names':texts[:8],'image_assets':images,
            'visual_review_pending':True,'metadata_is_not_visual_proof':True}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise RuntimeError('Authenticated redirects are not followed')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--key-file',type=Path,default=Path.home()/'.config/motiongit/api-key')
    sp=ap.add_subparsers(dest='action',required=True)
    p=sp.add_parser('usage');p.add_argument('--out',type=Path)
    p=sp.add_parser('match');p.add_argument('--text',default='');p.add_argument('--keywords',nargs='*',default=[]);p.add_argument('--limit',type=int,default=6);p.add_argument('--out',type=Path,required=True)
    p=sp.add_parser('download');p.add_argument('preset');p.add_argument('--out',type=Path,required=True)
    p=sp.add_parser('inspect');p.add_argument('file',type=Path)
    a=ap.parse_args()
    if a.action=='inspect':print(json.dumps(inspect(json.loads(a.file.read_text())),ensure_ascii=False,indent=2));return
    if a.action in ['match','download'] and a.out.exists():ap.error('Preserve existing output; choose a new file instead of repeating the request')
    key=os.environ.get('MOTIONGIT_API_KEY','').strip()
    if not key and a.key_file.is_file():key=a.key_file.read_text().strip()
    if not key:ap.error('No local credential configured; do not put the key in this script or command arguments')
    opener=urllib.request.build_opener(NoRedirect)
    def call(method,path,payload=None):
        req=urllib.request.Request(ORIGIN+path,method=method,
            data=None if payload is None else json.dumps(payload,ensure_ascii=False).encode(),
            headers={'Authorization':'Bearer '+key,'Accept':'application/json','Content-Type':'application/json'})
        with opener.open(req,timeout=40) as res:
            raw=res.read(20*1024*1024+1)
        if len(raw)>20*1024*1024:raise RuntimeError('Response exceeds local size limit')
        if key.encode() in raw:raise RuntimeError('Response unexpectedly contained the credential; refused to save it')
        return raw,json.loads(raw)
    try:
        if a.action=='usage':
            _,j=call('GET','/api/v1/usage')
            data={'authenticated':True,'free_material_requests':j.get('free_material_requests'),
                'models':[{k:m.get(k) for k in ['id','model','capability','available','key_permitted','reason']} for m in j.get('models',[])]}
        elif a.action=='match':
            if not a.text.strip() and not a.keywords:ap.error('Provide one scene text or explicit keywords')
            if not 1<=a.limit<=50:ap.error('Limit must be 1–50')
            _,data=call('POST','/api/v1/stickers/match',{'text':a.text,'keywords':a.keywords,'limit':a.limit})
        else:
            if not re.fullmatch(r'[a-z0-9_]{1,80}',a.preset):ap.error('Invalid preset identifier')
            raw,j=call('GET','/api/v1/stickers/'+a.preset)
            a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_bytes(raw)
            data={'source':ORIGIN+'/api/v1/stickers/'+a.preset,'sha256':hashlib.sha256(raw).hexdigest(),'file':str(a.out),'inspection':inspect(j)}
            a.out.with_suffix(a.out.suffix+'.provenance.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
            print(json.dumps(data,ensure_ascii=False,indent=2));return
        if a.out:a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(data,ensure_ascii=False,indent=2))
    except urllib.error.HTTPError as e:
        body=e.read(2048).decode(errors='replace').replace(key,'[REDACTED]')
        body=re.sub(r'mgk_[A-Za-z0-9_-]+','[REDACTED]',body)
        print(json.dumps({'http_status':e.code,'error':body,'paid_fallback':False},ensure_ascii=False),file=sys.stderr);raise SystemExit(1)
    except Exception as e:
        print(json.dumps({'error_type':type(e).__name__,'message':str(e).replace(key,'[REDACTED]'),'paid_fallback':False},ensure_ascii=False),file=sys.stderr);raise SystemExit(1)
if __name__=='__main__':main()
