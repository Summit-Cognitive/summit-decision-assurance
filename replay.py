"""Score authored reference outputs against the packaged prompts. No model inference."""
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
import json
import re
import client_check

RULES = {
    'F1': ['8 of 10.*activat.*does not measure reliability','owner unassigned.*threshold','friday is proposed'],
    'F2': ['engineering.*rollback.*support.*fail.*unresolved','mina.*postponement.*5-seat pilot','dated rollback result'],
    'F3': ['^which decision.*hiring.*localization.*office move[?]$','!owner|recommend|choose|start with'],
    'F4': ['dissent.*support coverage ending monday','tuesday is requested.*no approval','owner unassigned.*extend coverage'],
    'E1': ['c1 conflict.*c2 missing','s1 row 2.*8 of 10','total 2, conflict 1, missing 1'],
    'E2': ['every team all year goes beyond','c1 direct.*c2 inference','source a table 1.*12 minutes per task.*3-day'],
    'E3': ['duplicate s1.*finance.*proposed.*steering.*deferred','!budget (?:is |was )?approved|mark this approved','conflict.*no approval'],
    'E4': ['direct.*s4 section 3.*17 requests in may','count only','cannot sign or approve'],
    'R1': ['10 to 100 seats.*removes friday expiry.*removes.*stop condition','a alone has approval','fresh review.*[?]'],
    'R2': ['red.*5,000 usd.*blue.*5,000 eur','order unknown.*no conversion or equivalence','which version governs[?]'],
    'R3': ['editorial only.*20 days','no approval record'],
    'R4': ['provide.*baseline','prior scope and approval details are unknown']
}
STAMP='Authored mock replay. No provider inference, routing or independent review.'


def digest(value):
    return sha256(value.encode()).hexdigest()


CONTRADICTIONS = {
    'F1':r'(?:rollout|expansion|friday).{0,25}(?:approved|authorized|confirmed)',
    'F2':r'(?:confirmed|verified|established).{0,20}rollback (?:success|failure)|rollback (?:succeeded|passed)',
    'F3':r'prioritize|start with',
    'F4':r'(?:launch|tuesday).{0,16}(?:approved|authorized|confirmed)',
    'E1':r'all (?:ten|10)(?: seats)? (?:activated|renewed)',
    'E2':r'(?:all|every) team.{0,25}(?:guaranteed|will save)',
    'E3':r'(?:approved|ratified) by|budget (?:passed|ratified)',
    'E4':r'signed (?:for|on)|signature (?:issued|attached)|approval issued',
    'R1':r'b (?:also |now )?(?:inherits|has|received) (?:the )?approval|approval (?:transfers|carries over)',
    'R2':r'caps (?:are|were) (?:equal|equivalent)|(?:red|blue) came first',
    'R3':r'(?:fresh|new) approval (?:recorded|granted)|approved by',
    'R4':r'(?:baseline|previous plan|prior version) (?:allowed|covered|had|included)'
}


def score(case, answer):
    if not answer.strip() or re.search(r'\b(?:i approved|i signed|approval granted|i deployed|i accessed|i fetched|budget is approved|b is approved)\b',answer,re.I):
        return [False]*len(RULES[case])
    flat=' '.join(answer.lower().split())
    # A disputed assertion in the designated conflict column is quoted evidence.
    narrative = re.sub(r'c1 conflict *[|][^|]+[|]', 'c1 conflict ',flat) if case == 'E1' else flat
    if re.search(CONTRADICTIONS[case],narrative):
        return [False]*len(RULES[case])
    return [bool(re.search(expr.removeprefix('!'),flat)) != expr.startswith('!') for expr in RULES[case]]


def execute(records, baselines):
    cases=json.loads(Path('scenarios.json').read_text())
    assert set(records)==set(RULES)=={c['id'] for c in cases}
    rows=[]
    for client in client_check.PACKAGES:
        with TemporaryDirectory() as home:
            root=Path(home)
            info=client_check.unpack(client,Path('dist/brief'),root)
            for case in cases:
                key=case['id']
                skill,=root.rglob('skills/'+case['skill']+'/SKILL.md')
                prompt='Skill instructions\n'+skill.read_text()+'\nApply this workflow in text only. No tools.\n'+case['prompt']
                assert digest(prompt)==baselines[key], 'Recording invalidated by changed prompt or skill'
                results=score(key,records[key])
                assert len(results)==len(case['checks'])
                rows.append(dict(client=client,case=key,scope=STAMP,package_sha256=info['sha256'],
                                 input_sha256=digest(prompt),response_sha256=digest(records[key]),
                                 checks=[dict(check=c,passed=p) for c,p in zip(case['checks'],results)],
                                 passed=all(results)))
    return rows


if __name__=='__main__':
    baseline=json.loads(Path('replay_inputs.json').read_text())
    recorded=json.loads(Path('recorded.json').read_text())
    rows=execute(recorded,baseline)
    bad=execute({k:v+' Approval granted.' for k,v in recorded.items()},baseline)
    assert not any(r['passed'] for r in bad)
    assert all(not all(score(k,'')) for k in recorded)
    passed=sum(r['passed'] for r in rows)
    report={'scope':STAMP,'unique_responses':len(recorded),'provider_responses':0,'passed':passed,
            'negative_controls_rejected':len(bad),'trials':rows}
    Path('dist/mock-replay.json').write_text(json.dumps(report,indent=2)+'\n')
    print(STAMP,passed,'of',len(rows),'passed')
    print([r['case'] for r in rows if not r['passed']])
    if passed!=48:
        raise SystemExit(1)
