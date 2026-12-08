"""Bind new experiment records to clean source revisions and exact script bytes."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--head',type=Path,required=True);args=p.parse_args()
def digest(path):
 with path.open('rb') as handle:return hashlib.file_digest(handle,'sha256').hexdigest()
def git(checkout,*argv):return subprocess.check_output(['git',*argv],cwd=checkout,text=True).strip()
base=git(args.base,'rev-parse','HEAD')
def bind(template,checkout,files,cards=8):
 record=json.loads((root/template).read_text());record['checkout']=str(checkout.resolve());record['source_head']=git(checkout,'rev-parse','HEAD');record['source_base']=base;record['source_tree']=git(checkout,'rev-parse','HEAD^{tree}');assert not git(checkout,'status','--porcelain','--untracked-files=no');record['source_dirty']=[];record['cards']=cards
 record['source_files']={name:digest(checkout/name) for name in record['source_files'] if (checkout/name).is_file() and not name.startswith('benchmarks/')}
 record['harness_files']={name:digest(root/name) for name in files}
 assert digest(root/'inputs/latents.pt')==record['latent_file_sha256']
 return record
def save(path,data):path.write_text(json.dumps(data,indent=2)+'\n')
correctness_files=('launch.sh','decode_bench_v2.py','precision_capture.py','configurations.json','run_correctness.sh','analyze.py')
timing_files=('launch.sh','decode_timing.py','precision_capture.py','validate_timing.py','timing-configurations.json')
save(root/'freeze.json',bind('template-freeze.json',args.head,correctness_files))
save(root/'freeze-main.json',bind('template-freeze.json',args.base,correctness_files))
save(root/'timing-freeze.json',bind('template-timing-freeze.json',args.head,timing_files))
save(root/'timing-freeze-main.json',bind('template-timing-freeze-main.json',args.base,timing_files))
for cards in (1,2):
 folder=root/f'topology-p{cards}'
 for name,checkout in (('freeze.json',args.head),('freeze-main.json',args.base)):
  record=bind('template-freeze.json',checkout,(),cards);record['harness_files']={name:digest(folder/name) for name in ('launch.sh','decode_bench_v2.py','precision_capture.py','configurations.json','../stage_subset.py','../run_topologies.sh','../validate_topologies.py')};save(folder/name,record)
stage_devices='/opt/tiger/liangbowen/.agents/tools/npu-scheduler/stage_devices.py'
stages=[]
for arm in json.loads((root/'timing-configurations.json').read_text()):
 cmd=[sys.executable,stage_devices,'--cards','8','--','/bin/bash',str(root/'launch.sh'),'timing',arm]
 stages.append({'name':arm,'warmup':[*cmd,'warmup'],'validate':[sys.executable,str(root/'validate_timing.py')],'formal':[*cmd,'formal'],'formal_runs':1})
save(root/'timing-plan.json',{'stages':stages})
stages=[]
for arm in ('main','pr'):
 cmd=[sys.executable,stage_devices,'--cards','8','--','/bin/bash',str(root/'launch.sh'),'t2va',arm]
 stages.append({'name':arm,'warmup':[*cmd,'warmup'],'validate':[sys.executable,str(root/'validate_t2va.py')],'formal':[*cmd,'formal'],'formal_runs':1})
save(root/'t2va-plan.json',{'stages':stages})
print('Bound clean main/head, full latent, source and harness identities')
