import json,os
from pathlib import Path
root=Path(os.environ['NPUQ_PHASE_DIR']);results={}
for cards in (1,2):
 arms={}
 for arm in ('main-default','native-default','equivalent-json','batch-json','geometry-json'):
  rows=[json.loads((root/f'p{cards}'/arm/f'rank-{rank}.json').read_text()) for rank in range(cards)]
  assert all(row['status']=='complete' and row['rank']==rank and row['world']==cards for rank,row in enumerate(rows))
  arms[arm]=rows[0]
 reference=arms['main-default']
 for arm in ('native-default','equivalent-json','batch-json'):
  assert arms[arm]['full']==reference['full'] and arms[arm]['stream']==reference['stream']
  assert not arms[arm]['schedule'].get('active',False)
 results[f'p{cards}']={'records':cards*5,'arms':arms,'default_and_json_match_same_topology_main':True}
(root/'topology-validation.json').write_text(json.dumps(results,indent=2)+'\n')
print('P1/P2: 15 rank records, complete-input default/JSON byte parity; geometry outputs captured')
