"""Verify actual model-visible initial feedback and feedback-tool responses."""
if not __debug__:
    raise RuntimeError("Run without -O or PYTHONOPTIMIZE")

import argparse
import json
from pathlib import Path
from clinical_skill_loop.learning.feedback import visible_prediction
from scripts.evaluation.initialization import verify_unstarted_session

def verify_unstarted_reflection(folder, indexed_step):
    """Require positive evidence of initialization failure, not merely empty logs."""
    result = json.loads((folder / 'result.json').read_text())
    step = json.loads((folder.parent / 'step.json').read_text())
    assert step == indexed_step
    assert verify_unstarted_session(result, [])
    assert result['skill_hash_before'] == result['skill_hash_after']
    assert step['reflection_status'] == 'error' and step['update_status'] == 'rejected'
    assert step['version_before'] == step['version_after']

def verify(root, limit=None, recorded_root=None, feedback_mode="score-only-trajectory"):
    assert feedback_mode in {"score-only-trajectory", "trajectory-only"}
    root=Path(root);manifest=json.loads((root/'manifest.json').read_text());steps=json.loads((root/'steps.json').read_text())
    recorded_root = Path(recorded_root).resolve() if recorded_root else root.resolve()
    if limit is not None:
        assert 0 < limit <= len(steps), 'Requested prefix is not complete'
        steps = steps[:limit]
    ancestor = manifest
    while True:
        assert ancestor['feedback'] == feedback_mode
        if 'parent' not in ancestor:
            break
        ancestor = ancestor['parent']['manifest']
    assert not json.loads((root/'skills/v0/manifest.json').read_text())['files']
    counts={'training_cases':len(steps),'initial_messages':0,'read_case_results':0,'history_results':0,
            'unstarted_reflections':0, 'unstarted_positions':[]}
    private=[json.loads((root/'steps'/f'{i:04d}'/'solve/prediction.json').read_text()) for i in range(len(steps))]
    assert all('expected_label' in p for p in private)
    for i in range(len(steps)):
        folder=root/'steps'/f'{i:04d}'/'reflection';context=json.loads((folder/'context.json').read_text())
        assert context['feedback_mode']==feedback_mode
        case_root, ancestor = recorded_root, manifest
        while 'parent' in ancestor and i < ancestor['parent']['training_cases']:
            case_root = Path(ancestor['parent']['path'])
            ancestor = ancestor['parent']['manifest']
        assert context['cases']==[str(case_root/'steps'/f'{j:04d}'/'solve') for j in range(i+1)]
        lines = (folder/'events.jsonl').read_text().splitlines()
        if not lines:
            verify_unstarted_reflection(folder, steps[i])
            counts['unstarted_reflections'] += 1
            counts['unstarted_positions'].append(i)
            continue
        calls={};initial=0
        for line in lines:
            e=json.loads(line);d=e['data']
            if e['type']=='user/message':
                for b in d['content']:
                    if b.get('type')=='text' and b.get('text','').startswith('Reflect on completed training case at position'):
                        text=b['text'];value=json.loads(text[text.index('{'):])
                        assert value==visible_prediction(private[i],feedback_mode)
                        counts['initial_messages']+=1;initial+=1
            elif e['type']=='tool/call':
                args=d['arguments'];calls[d['callId']]=(d['name'],json.loads(args) if isinstance(args,str) else args)
            elif e['type']=='tool/result':
                for b in d['message']['content']:
                    if b.get('type')!='tool-result' or b.get('isError'):continue
                    name,args=calls[b['toolCallId']]
                    if name not in ['mcp__feedback__read_case','mcp__feedback__list_history']:continue
                    text='\n'.join(x.get('text','') for x in b['content'] if x.get('type')=='text')
                    if name.endswith('list_history'):
                        # Harness flattens MCP list items into consecutive JSON objects.
                        values=[];decoder=json.JSONDecoder();remaining=text.strip()
                        while remaining:
                            value,end=decoder.raw_decode(remaining);values.append(value);remaining=remaining[end:].strip()
                        payload=values[0] if len(values)==1 and isinstance(values[0],list) else values
                    else:
                        payload=json.loads(text)
                    if name.endswith('read_case'):
                        j=args['position'];assert 0<=j<=i
                        assert payload['prediction']==visible_prediction(private[j],feedback_mode)
                        counts['read_case_results']+=1
                    else:
                        expected = [{'position': j} for j in range(i+1)]
                        if feedback_mode == 'score-only-trajectory':
                            expected = [{'position':j,'score':{'correct':private[j]['score']['correct']}} for j in range(i+1)]
                        assert payload == expected
                        counts['history_results']+=1
        assert initial==1
    return counts

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--limit", type=int, help="Check this completed training prefix")
    parser.add_argument("--recorded-root", type=Path,
                        help="Original run path for relocated, unchanged artifacts")
    parser.add_argument("--feedback-mode", choices=["score-only-trajectory", "trajectory-only"],
                        default="score-only-trajectory")
    args = parser.parse_args()
    print(json.dumps(verify(args.run, args.limit, args.recorded_root, args.feedback_mode), indent=2))
