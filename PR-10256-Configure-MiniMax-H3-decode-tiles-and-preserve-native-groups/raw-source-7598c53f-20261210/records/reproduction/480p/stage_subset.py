"""Select one or two devices from this job's scheduler lease."""
import os,sys
if not os.environ.get('NPUQ_JOB_ID'):raise RuntimeError('A managed scheduler job is required')
lease=os.environ['NPUQ_PHYSICAL_DEVICES'].split(',');cards=int(sys.argv[1])
if cards not in (1,2) or cards>len(lease):raise ValueError('Subset must fit the leased devices')
selected=','.join(lease[:cards]);env=dict(os.environ,ASCEND_RT_VISIBLE_DEVICES=selected,ASCEND_VISIBLE_DEVICES=selected,NPUQ_STAGE_PHYSICAL_DEVICES=selected,NPUQ_STAGE_LOGICAL_DEVICES=','.join(map(str,range(cards))))
os.execvpe(sys.argv[2],sys.argv[2:],env)
