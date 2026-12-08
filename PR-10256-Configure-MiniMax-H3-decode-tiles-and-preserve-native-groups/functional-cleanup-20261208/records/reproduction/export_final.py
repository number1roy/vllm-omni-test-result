"""Export final-head evidence, raw records and generated media without replacing history."""
import hashlib,json,os,shutil,zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
session=Path('/opt/tiger/liangbowen/session/2026-12-08-pr10256-functional-cleanup')
patches=Path('/opt/tiger/liangbowen/patches/lbw/pr10256-functional-cleanup-20261208')
freeze=json.loads((root/'freeze.json').read_text());head=freeze['source_head'];short=head[:8]
dest=root/f'evidence-{short}';dest.mkdir(exist_ok=False);records=dest/'records';media=dest/'media';media.mkdir()
index={'source_base':freeze['source_base'],'source_head':head,'source_tree':freeze['source_tree'],'runs':{},'outputs':{}}
def read(path):return json.loads(path.read_text())
def digest(path):
 with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def copy(source,target,large=False):
 target.parent.mkdir(parents=True,exist_ok=True)
 if large and source.stat().st_dev==target.parent.stat().st_dev:os.link(source,target)
 else:shutil.copy2(source,target)
def product(source,name,source_head,extra=None):
 target=media/name;copy(source,target,large=source.suffix in ('.pt','.rgb'));index['outputs'][name]={'source_head':source_head,'bytes':target.stat().st_size,'sha256':digest(target),**(extra or {})}
receipts={}
for name in ('cpu','correctness','topologies','performance'):
 path=root/f'{name}-receipt.json';row=read(path);assert row['state']=='succeeded' and row['result']['drained'];receipts[name]=row;index['runs'][name]={'job_id':row['id'],'devices':row['devices']};copy(path,records/path.name);directory=Path(row['directory'])
 for file in sorted(directory.rglob('*')):
  if file.is_file() and file.suffix in ('.json','.log','.headers'):copy(file,records/name/file.relative_to(directory))
for path in sorted(root.glob('*receipt.json')):
 if 'attempt' not in path.name and 'queue-order' not in path.name:continue
 row=read(path);copy(path,records/'attempts'/path.name)
 directory=Path(row['directory'])
 for file in sorted(directory.rglob('*')):
  if file.is_file() and file.suffix in ('.json','.log','.headers'):copy(file,records/'attempts'/path.stem/file.relative_to(directory))
correct=Path(receipts['correctness']['directory'])/'command'
for arm in read(root/'configurations.json'):
 capture=correct/arm/'stream-fp32.pt'
 if capture.exists():
  row=read(correct/arm/'rank-0.json');product(capture,f'{arm}-stream-fp32.pt',row['source_head'],{'stream':row['stream'][0]})
performance=receipts['performance']
for phase in performance['result']['phases']:
 if not phase['phase'].endswith('.formal1'):continue
 arm=phase['phase'].removesuffix('.formal1');directory=Path(phase['directory'])
 if arm in read(root/'timing-configurations.json'):
  row=read(directory/'rank-0.json');product(directory/'frames.rgb',f'{arm}-frames.rgb',row['source_head'],{'shape':[294,480,864,3]})
 elif arm in ('main','pr'):
  launch=read(directory/'launch.json')
  for label in launch['labels']:
   if label.startswith('formal'):product(directory/f'{label}.mp4',f't2va-{arm}-{label}.mp4',launch['head'])
topology=Path(receipts['topologies']['directory'])/'command'
for cards in (1,2):
 for arm in ('main-default','geometry-json'):
  directory=topology/f'p{cards}'/arm;row=read(directory/'rank-0.json')
  for name in ('stream-fp32.pt','frames.rgb'):product(directory/name,f'p{cards}-{arm}-{name}',row['source_head'])
for folder_name in ('geometry-media','t2va-media','topology-media','formal-pair-quality'):
 folder=root/folder_name
 for path in sorted(folder.iterdir()):
  if path.suffix in ('.json','.log'):copy(path,records/folder_name/path.name)
  elif path.suffix=='.mp4':
   source_head=freeze['source_base'] if (folder_name=='t2va-media' and path.name.startswith('main-')) or (folder_name=='topology-media' and '-native.' in path.name) else head
   product(path,folder_name+'-'+path.name,source_head)
  elif path.suffix=='.png':product(path,folder_name+'-'+path.name,head,{'source_heads':[freeze['source_base'],head],'purpose':'aligned viewing comparison'})
for path in root.iterdir():
 if path.is_file() and path.suffix in ('.py','.sh','.json','.md') and not path.name.endswith('-submit.json'):copy(path,records/'reproduction'/path.name)
for cards in (1,2):
 for path in (root/f'topology-p{cards}').iterdir():
  if path.is_file() and path.suffix in ('.py','.sh','.json'):copy(path,records/'reproduction'/f'topology-p{cards}'/path.name)
for path in (root/'inputs').iterdir():copy(path,records/'inputs'/path.name)
for name in ('cpu-final','mypy-final','ruff-final','format-final','markdown-final','marks-final','spdx-final','imports-final','torch-cuda-final','static-final'):
 path=session/f'{name}-{short}.log'
 if path.exists():copy(path,records/path.name)
for name in (f'INDEPENDENT-CODE-{short}.md',f'IMREVIEW-CODE-{short}.md',f'IMREVIEW-FINAL-{short}.md','BENCHMARK-RETIREMENT.md','CLEANUP-MAPPING.md','ENVIRONMENT-CLEANUP.md'):
 path=session/name
 if path.exists():copy(path,records/'review'/name)
for name in (f'INDEPENDENT-CODE-VALIDATED-{short}.md',f'INDEPENDENT-FINAL-{short}.md','pr-body-live-refreshed.md','github-pr-refresh.json','github-threads-refresh.json',f'static-final-{short}.json'):
 path=session/name
 if path.exists():copy(path,records/'review'/name)
copy(patches/f'final-pr-{short}.patch',records/f'final-pr-{short}.patch')
(root.parent/'ARCHIVE-INDEX.json').exists() and copy(root.parent/'ARCHIVE-INDEX.json',records/'ARCHIVE-INDEX.json')
(records/'output-index.json').write_text(json.dumps(index,indent=2)+'\n')
archive=dest/f'pr10256-{short}-records.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as handle:
 for path in records.rglob('*'):
  if path.is_file():handle.write(path,path.relative_to(records))
with zipfile.ZipFile(archive) as handle:
 assert handle.testzip() is None
 assert all(not name.endswith(('.mp4','.rgb','.mkv')) for name in handle.namelist())
 assert all(not name.endswith('.pt') or name.startswith('inputs/') for name in handle.namelist())
(dest/'SHA256SUMS').write_text(''.join(f'{digest(path)}  {path.relative_to(dest)}\n' for path in [archive,*sorted(media.iterdir())]))
print(dest)
