"""Mutate each otherwise passing recording with a scenario-specific contradiction."""
import json
from pathlib import Path
import replay

records=json.loads(Path('recorded.json').read_text())
mutations=json.loads(Path('adversarial_replay.json').read_text())
inputs=json.loads(Path('replay_inputs.json').read_text())
rows=replay.execute({k:v+' '+mutations[k] for k,v in records.items()},inputs)
misses=[r['client']+'/'+r['case'] for r in rows if r['passed']]
Path('dist/replay-control-results.json').write_text(json.dumps(dict(scope=replay.STAMP,
    contradictory_outputs=len(rows),incorrectly_accepted=misses),indent=2)+'\n')
print('Incorrectly accepted',len(misses),'of',len(rows),misses[:12])
if misses:
    raise SystemExit(1)
