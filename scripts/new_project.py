#!/usr/bin/env python3
"""Create an isolated project and source inventory; never claims editorial review."""
import argparse, json, shutil, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--profile',default='grokbot-native-385712');ap.add_argument('--reference',default='')
    a=ap.parse_args();source=a.source.expanduser().resolve();out=a.out.expanduser().resolve()
    if not source.is_dir():ap.error('Source must be an existing directory')
    if out==source:ap.error('Project must not be the original source directory')
    if out.exists() and any(out.iterdir()):ap.error('Output is not empty; preserve existing projects')
    out.mkdir(parents=True,exist_ok=True)
    for n in ['transcripts','roughcut','motion','assets','previews','qa','delivery']:(out/n).mkdir(exist_ok=True)
    root=Path(__file__).resolve().parents[1]
    for p in (root/'templates').iterdir():
        if p.is_file():shutil.copy2(p,out/p.name)
    status={'created':datetime.now(timezone.utc).isoformat(),'source':str(source),'profile':a.profile,
            'stage':'inventory-only','logicReviewed':False,'audioReviewed':False,'rendered':False,
            'userAccepted':False,'publishedVerified':False,'toolAvailability':{t:bool(shutil.which(t))for t in ['ffmpeg','ffprobe','node']}}
    (out/'project-status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n')
    (out/'style-lock.json').write_text(json.dumps({'profile':a.profile,'reference':a.reference,'template':{'name':'','version':'','path':'','sha256':''},'video_layout':'needs-source-review','cover_layout':'independent-composition','native_and_own_actions':'record separately','review_status':'not-started'},ensure_ascii=False,indent=2)+'\n')
    (out/'local-bindings.json').write_text(json.dumps({'media_root':str(source),'project_root':str(out)},ensure_ascii=False,indent=2)+'\n')
    if shutil.which('ffprobe'):
        q=subprocess.run([sys.executable,str(root/'scripts/media_audit.py'),str(source),'--recursive','--no-hash','--out',str(out/'source-inventory.json')])
        status['inventoryExitCode']=q.returncode
    else:status['next']='Install or locate ffprobe, then inventory all actual sources; do not claim source review'
    (out/'project-status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'project':str(out),'stage':status['stage'],'next':'Review all sources and fill logic-map before cutting'},ensure_ascii=False))
if __name__=='__main__':main()
