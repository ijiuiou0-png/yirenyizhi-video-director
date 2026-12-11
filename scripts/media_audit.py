#!/usr/bin/env python3
"""Read-only inventory or technical export checks. Never asserts visual approval."""
import argparse, hashlib, json, re, shutil, subprocess
from pathlib import Path

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''): h.update(b)
    return h.hexdigest()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('path',type=Path);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--check',action='store_true');ap.add_argument('--recursive',action='store_true');ap.add_argument('--no-hash',action='store_true');a=ap.parse_args()
    fp=shutil.which('ffprobe');ff=shutil.which('ffmpeg')
    if not fp or (a.check and not ff):ap.error('ffprobe is required; --check also requires ffmpeg')
    if not a.path.exists():ap.error('Source does not exist')
    extensions={'.mp4','.mov','.mkv','.m4v','.lrv','.m4a','.wav','.mp3','.aac','.png','.jpg','.jpeg','.webp'}
    candidates=a.path.rglob('*') if a.recursive else a.path.iterdir() if a.path.is_dir() else []
    paths=[a.path] if a.path.is_file() else sorted(p for p in candidates if p.is_file() and p.suffix.lower() in extensions and not any(part.startswith('.') for part in p.relative_to(a.path).parts))
    rows=[];failed=False
    for p in paths:
        try:m=json.loads(subprocess.check_output([fp,'-v','error','-show_streams','-show_format','-of','json',str(p)],stderr=subprocess.PIPE))
        except (subprocess.CalledProcessError,json.JSONDecodeError) as e:
            rows.append({'path':str(p.resolve()),'probeError':str(e),'role':'review-required'});failed=True;continue
        r={'path':str(p.resolve()),'bytes':p.stat().st_size,'sha256':None if a.no_hash else sha(p),'hashDeferred':a.no_hash,'probe':m,'role':'proxy' if p.suffix.lower()=='.lrv' else 'review-required'}
        if a.check:
            has_v=any(s['codec_type']=='video' for s in m['streams']);has_a=any(s['codec_type']=='audio' for s in m['streams'])
            cmd=[ff,'-hide_banner','-i',str(p)]
            if has_v:cmd+=['-vf','blackdetect=d=0.15:pix_th=0.05']
            if has_a:cmd+=['-af','silencedetect=noise=-50dB:d=0.6,loudnorm=I=-18:TP=-1.5:LRA=11:print_format=json']
            q=subprocess.run(cmd+['-f','null','-'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,text=True)
            loud=re.findall(r'\{[^{}]*"input_i"[^{}]*\}',q.stderr,re.S)
            r['technical']={'decodeExit':q.returncode,'loudness':json.loads(loud[-1]) if loud else None,'black':re.findall(r'black_start:[^\n]*',q.stderr),'silence':re.findall(r'silence_(?:start|end):[^\n]*',q.stderr)}
            failed|=q.returncode!=0
            a.out.parent.mkdir(parents=True,exist_ok=True);(a.out.parent/(p.stem+'.decode.log')).write_text(q.stderr)
        rows.append(r)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps({'files':rows,'continuousHumanReview':False,'userStyleApproval':False,'publicationVerified':False},ensure_ascii=False,indent=2))
    print(json.dumps({'files':len(rows),'output':str(a.out),'decodeFailed':failed},ensure_ascii=False));raise SystemExit(1 if failed else 0)
if __name__=='__main__':main()
