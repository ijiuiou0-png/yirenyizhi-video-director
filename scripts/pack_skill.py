#!/usr/bin/env python3
"""Export only the owned portable layer; scan, hash and verify its archive."""
import argparse, hashlib, json, re, zipfile
from pathlib import Path, PurePosixPath

PATTERNS=[r'\bmgk_[A-Za-z0-9_-]{12,}\b',r'\bgh[pousr]_[A-Za-z0-9]{20,}\b',
          r'\bsk-[A-Za-z0-9_-]{20,}\b',r'Bearer\s+[A-Za-z0-9._~-]{20,}',
          r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
          r'/Users/[A-Za-z0-9._-]+/',r'/Volumes/[A-Za-z0-9._-]+/']
TEXT_SUFFIXES={'.md','.py','.json','.yaml','.yml','.txt'}

def scan(data,name):
    text=data.decode('utf-8')
    for i,pattern in enumerate(PATTERNS):
        if re.search(pattern,text):raise ValueError(f'Portable scan failed in {name}; rule {i+1}. Values are not printed.')

def verify(path):
    with zipfile.ZipFile(path)as z:
        infos=z.infolist()
        if len(infos)>500 or sum(i.file_size for i in infos)>50*1024*1024:raise ValueError('Unexpected archive size')
        names=[i.filename for i in infos]
        if len(names)!=len(set(names)):raise ValueError('Duplicate archive entries')
        for n in names:
            p=PurePosixPath(n)
            if p.is_absolute() or '..' in p.parts or '\\' in n:raise ValueError('Unsafe archive path')
        manifest_name=next(n for n in names if n.endswith('/SHA256SUMS.json'))
        manifest=json.loads(z.read(manifest_name));root=manifest_name.rsplit('/',1)[0]
        expected={root+'/'+x['path'] for x in manifest['files']}|{manifest_name}
        if set(names)!=expected:raise ValueError('Manifest entry set differs from actual archive')
        for row in manifest['files']:
            raw=z.read(root+'/'+row['path']);scan(raw,row['path'])
            if len(raw)!=row['bytes'] or hashlib.sha256(raw).hexdigest()!=row['sha256']:raise ValueError('Archive content mismatch')
        return {'verified':True,'files':len(manifest['files']),'version':manifest['version'],'archive_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--skill',type=Path,default=Path(__file__).resolve().parents[1]);ap.add_argument('--out',type=Path);ap.add_argument('--verify',type=Path);a=ap.parse_args()
    if a.verify:print(json.dumps(verify(a.verify),ensure_ascii=False));return
    if not a.out:ap.error('--out or --verify is required')
    if a.out.exists():ap.error('Archive already exists; choose a new dated name')
    root=a.skill.resolve();spec=json.loads((root/'portable-files.json').read_text());files=[]
    for name in spec['files']:
        rel=PurePosixPath(name);p=root.joinpath(*rel.parts)
        if rel.is_absolute() or '..' in rel.parts or '\\' in name:raise ValueError('Unsafe selected path')
        if p.is_symlink() or not p.resolve().is_relative_to(root) or not p.is_file():raise ValueError('Missing or nonlocal selected file: '+name)
        if any(x in ['assets','personal','node_modules','.git','__pycache__'] for x in rel.parts) or p.suffix.lower() not in TEXT_SUFFIXES:raise ValueError('Third-party or nonportable file type: '+name)
        raw=p.read_bytes();scan(raw,name);files.append((name,raw))
    sums={'skill':root.name,'version':spec['version'],'files':[{'path':n,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}for n,b in files]}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(a.out,'w',zipfile.ZIP_DEFLATED)as z:
        for n,b in files:z.writestr(root.name+'/'+n,b)
        z.writestr(root.name+'/SHA256SUMS.json',json.dumps(sums,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(verify(a.out),ensure_ascii=False))
if __name__=='__main__':main()
