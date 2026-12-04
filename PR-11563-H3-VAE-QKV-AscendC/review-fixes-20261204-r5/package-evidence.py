import concurrent.futures, gzip, hashlib, io, json, os, tarfile, time
from pathlib import Path
OUT=Path(__file__).parent
ROOT=Path('/opt/tiger/liangbowen')
WINDOW=ROOT/'benchmark/h3-vae-qkv-review-20261204-abba-r4-power32'
SESSION=ROOT/'session/2026-12-03-h3-qkv-review-fixes'
class TrackedReader:
    def __init__(self, path): self.file=path.open('rb'); self.digest=hashlib.sha256()
    def read(self, size=-1):
        data=self.file.read(size); self.digest.update(data); return data
    def close(self): self.file.close()
def pack(name, entries):
    rows=[]; start=time.time(); dest=OUT/name
    with dest.open('wb') as raw, gzip.GzipFile(fileobj=raw,mode='wb',compresslevel=1,mtime=0,filename='') as gz, tarfile.open(fileobj=gz,mode='w|') as archive:
        archive.copybufsize=1024*1024
        for path, member in entries:
            info=archive.gettarinfo(str(path),arcname=member)
            if path.is_symlink(): raise RuntimeError('unexpected link '+str(path))
            reader=TrackedReader(path)
            try: archive.addfile(info, reader)
            finally: reader.close()
            rows.append({'path':str(path),'member':member,'bytes':path.stat().st_size,'sha256':reader.digest.hexdigest()})
    digest=hashlib.sha256()
    with dest.open('rb') as stream:
        for data in iter(lambda:stream.read(8*1024*1024),b''): digest.update(data)
    result={'asset':name,'size':dest.stat().st_size,'sha256':digest.hexdigest(),'members':rows,'elapsed_seconds':time.time()-start}
    (OUT/(name+'.manifest.json')).write_text(json.dumps(result,indent=2)+'\n')
    assert result['size']<2000000000, result['size']
    print(json.dumps({'asset':name,'size':result['size'],'sha256':result['sha256'],'members':len(rows)}),flush=True)
    return result
entries=[]
def add_tree(path,prefix,omit_large_outputs=True):
    for base,dirs,files in os.walk(path):
        dirs[:]=[d for d in dirs if d not in {'__pycache__','.git','cache','deps','deps-r3','tool-deps'}]
        for file in sorted(files):
            p=Path(base)/file
            if p.is_symlink() or p.suffix in {'.pt','.mp4','.pyc'}: continue
            if p.stat().st_size>64*1024*1024: continue
            entries.append((p,str(Path(prefix)/p.relative_to(path))))
add_tree(WINDOW,'window')
add_tree(ROOT/'benchmark/h3-vae-qkv-review-20261203-abba-r3/package','package')
for path in [ROOT/'benchmark/h3-vae-qkv-review-20261203-abba-r1',ROOT/'benchmark/h3-vae-qkv-review-20261203-abba-r2',ROOT/'benchmark/h3-vae-qkv-review-20261203-abba-r3']:
    if path.exists(): add_tree(path,'historical/'+path.name)
for path in [ROOT/'benchmark/h3-vae-qkv-review-20261204-cpu-r5',ROOT/'benchmark/h3-vae-qkv-review-20261203-cpu-r2',ROOT/'benchmark/h3-vae-qkv-review-20261203-cpu-r1',ROOT/'benchmark/h3-vae-qkv-review-20261203-npu-app-r2']:
    if path.exists(): add_tree(path,'tests/'+path.name)
for repo in ('vllm-omni','mindie-sd'):
    path=SESSION/'final-review-r5'/repo
    for f in ('snapshot.json','score-final-r1.json','validation-result.json','evidence-packet.json','review.diff'):
        entries.append((path/f,'review/'+repo+'/'+f))
add_tree(ROOT/'patches/lbw/h3-vae-qkv-review-20261203/local-delivery-r5','patches')
for f in ('cpp-format-proof.json','old-type-authorization-and-apply.json','owner-precommit-source-parity.json','final-device-object-proof.json','test-comment-proof.json','new-test-mark-proof-r2.json','local-commits.json'):
    if 'authorization' not in f: entries.append((SESSION/'final-r5-approved'/f,'source-proofs/'+f))
for f in ('omni-proposed-types-precommit-r2.log','mindie-proposed-types-precommit-r2.log','owner-precommit-source-parity.json'):
    entries.append((SESSION/'final-r5-approved'/f,'checks/'+f))
entries.append((ROOT/'benchmark/h3-vae-qkv-review-20261203-abba-r3/source-package-identity.json','source-package-identity.json'))
entries.append((ROOT/'benchmark/h3-vae-qkv-ascendc-20261202-r3/evidence-package/input/480p.pt','input/480p.pt'))
model=Path('/opt/tiger/models/minimax-h3-whole/Ref2VA/video_vae')
for p in model.rglob('*'):
    if p.is_file() and not p.is_symlink() and p.suffix in {'.py','.json'} and p.stat().st_size<8*1024*1024: entries.append((p,'checkpoint-code/'+str(p.relative_to(model))))
unique={member:path for path,member in entries};entries=[(p,n) for n,p in sorted(unique.items())]
(OUT/'control-members.json').write_text(json.dumps([{'path':str(p),'member':n,'size':p.stat().st_size} for p,n in entries],indent=2)+'\n')
control=pack('h3-qkv-review-r5-control.tar.gz',entries)
groups=[]
for mode,nonce in [('off',276),('previous',277),('candidate',278),('off',279),('previous',280),('candidate',281)]:
    members=[(WINDOW/'attempt-01'/f'{mode}-{nonce}-video-{kind}.pt',f'outputs/{mode}-{nonce}-video-{kind}.pt') for kind in ('float','rgb')]
    groups.append((f'h3-qkv-review-r5-{mode}-{nonce}-tensors.tar.gz',members))
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    results=list(pool.map(lambda args:pack(*args),groups))
all_results=[control]+results
(OUT/'ASSET-MANIFEST.json').write_text(json.dumps(all_results,indent=2)+'\n')
print('ALL_ARCHIVES_COMPLETE',flush=True)
