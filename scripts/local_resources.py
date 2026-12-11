#!/usr/bin/env python3
"""Resolve private local resource bindings without bundling them into the Skill."""
import argparse, hashlib, json
from pathlib import Path

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('key',nargs='?')
    ap.add_argument('--index',type=Path,default=Path.home()/'.config/yirenyizhi-video-director/resources.json')
    ap.add_argument('--verify',action='store_true');a=ap.parse_args()
    if not a.index.is_file():
        print(json.dumps({'configured':False,'next':'Provide the local resource index or bind the reference and legitimately obtained template in this environment'}));return
    data=json.loads(a.index.read_text());resources=data.get('resources',{})
    if a.key:
        if a.key not in resources:ap.error('Resource key not found')
        resources={a.key:resources[a.key]}
    out={}
    for key,value in resources.items():
        row=dict(value);p=Path(row['path']).expanduser();row['exists']=p.exists()
        if a.verify and p.is_file() and row.get('sha256'):
            with p.open('rb')as f:row['sha256Matches']=hashlib.file_digest(f,'sha256').hexdigest()==row['sha256']
        out[key]=row
    print(json.dumps({'configured':True,'resources':out},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
