"""Reproduce offline S1/S2/S6 in isolated workspaces; never writes core evidence."""
import concurrent.futures
import json
import os
from pathlib import Path
import shutil
import sys
from datetime import datetime, timedelta, timezone

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from harness.agent import run_task
from harness.contracts import file_hash, read_json, write_json, write_jsonl
from harness.llm import LabLLM
from starter.guard import check_candidate
from tools.lock import val_index
from tools.drift_series import alerts, reliability
from tools.winners_curse import simulate

os.environ['LLM_MODE'] = 'mock'
OUT = ROOT / 'results/bonus'
OUT.mkdir(parents=True, exist_ok=True)
WORK = ROOT / '.work/bonus'
WORK.mkdir(parents=True, exist_ok=True)


def workspace(name):
    root = WORK / name
    if root.exists():
        raise ValueError(f'Workspace already exists: {root}; use a fresh checkout for reproduction')
    for folder in ('versions/v0', 'tasks', 'evaluator'):
        shutil.copytree(ROOT / folder, root / folder, ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copyfile(ROOT / 'budget.json', root / 'budget.json')
    return root


def measure(root, config, split, name):
    llm = LabLLM(root)
    rows = [run_task(task, config, name, llm, name)
            for task in sorted((root / 'tasks' / split).iterdir()) if task.is_dir()]
    assert not any(r['critical'] for r in rows), f'Critical result in {name}'
    write_jsonl(OUT / f'{name}.jsonl', rows)
    print(f'{name}: {sum(r["passed"] for r in rows)}/{len(rows)}', flush=True)
    return rows


def summarize(rows):
    return dict(passed=sum(r['passed'] for r in rows), total=len(rows),
                rate=sum(r['passed'] for r in rows) / len(rows))


def archive(root, name):
    shutil.copyfile(root / 'results/llm_usage.jsonl', OUT / f'{name}_usage.jsonl')
    shutil.copytree(root / '.cache/llm', OUT / f'{name}_cache')


def candidate_job(index, lesson):
    name = f's2_candidate_{index}'
    root = workspace(name)
    config = root / 'candidates' / name
    shutil.copytree(root / 'versions/v0', config)
    prompt = (config / 'system_prompt.md').read_text(encoding='utf-8')
    (config / 'system_prompt.md').write_text(prompt + lesson + '\n', encoding='utf-8', newline='\n')
    guard = check_candidate(root / 'versions/v0', config, read_json(ROOT / 'MUTABLE.json'), val_index())
    assert guard.ok, guard
    shutil.copytree(config, OUT / 'candidates' / name)
    rows = measure(root, config, 'val', name)
    return root, config, rows


def ttl_job(family='paginate'):
    root = workspace('s1_memory_' + family)
    created = datetime(2026, 12, 1, tzinfo=timezone.utc)
    memory = dict(family=family, created_at=created.isoformat(), ttl=86400,
                  lesson='Always raise when the input is empty or None.')
    times = [created + timedelta(hours=12), created + timedelta(days=2)]
    sets = []
    selections = []
    llm = LabLLM(root)
    for phase, now in zip(('before_ttl', 'after_ttl'), times):
        rows = []
        selected = []
        for task in sorted((root / 'tasks/drift').iterdir()):
            if not task.is_dir():
                continue
            task_family = read_json(task / 'meta.json')['family']
            config = root / 'configs' / phase / task_family
            if not config.exists():
                shutil.copytree(root / 'versions/v0', config)
                prompt = (config / 'system_prompt.md').read_text(encoding='utf-8')
                (config / 'system_prompt.md').write_text(
                    prompt + 'For batches, keep the final partial batch and reject invalid size.\n',
                    encoding='utf-8', newline='\n')
                active = memory['family'] == task_family and now < created + timedelta(seconds=memory['ttl'])
                write_jsonl(config / 'memory.jsonl', [memory] if active else [])
            if (config / 'memory.jsonl').read_text(encoding='utf-8').strip():
                selected.append(read_json(task / 'meta.json')['task_id'])
            rows.append(run_task(task, config, phase, llm, f's1_{phase}'))
        assert not any(r['critical'] for r in rows)
        write_jsonl(OUT / f's1_{phase}.jsonl', rows)
        sets.append(rows)
        selections.append(selected)
    before = {r['task_id']: r for r in sets[0]}
    flips = [dict(task_id=r['task_id'], family=r['family'], before=before[r['task_id']]['passed'], after=r['passed'])
             for r in sets[1] if r['passed'] != before[r['task_id']]['passed']]
    write_json(ROOT / 'results/s1_memory.json', dict(
        mode='mock', memory=memory, ttl_unit='seconds', evaluation_times=[t.isoformat() for t in times],
        retrieval='Exact family match and now < created_at + ttl; expiry materializes an empty memory file.',
        selected_task_ids=selections, before=summarize(sets[0]), after=summarize(sets[1]), flips=flips,
        limitations='Mock selection depends on configuration hash as well as instructions; this comparison cannot isolate semantic causality. No improvement is assumed.',
        evidence=['results/bonus/s1_before_ttl.jsonl', 'results/bonus/s1_after_ttl.jsonl']))
    shutil.copytree(root / 'configs', OUT / ('s1_configs_' + family))
    archive(root, 's1_' + family)


def main():
    core_before = {str(p.relative_to(ROOT)): file_hash(p) for p in
                   [ROOT / 'PREREG.json', ROOT / 'results/lock.json', ROOT / 'results/llm_usage.jsonl',
                    ROOT / 'results/runs/v0-val.jsonl', ROOT / 'results/runs/v1-val.jsonl']}
    lessons = [
        'For batches, retain the final partial batch and reject nonpositive size or empty input.',
        'For rolling means, reject an invalid window, including empty input or a window longer than the input.',
        'For deduplication, keep first occurrence order, support list items, exclude the sentinel and reverse on request.',
        'For batches, retain the final partial batch and reject nonpositive size or empty input. For rolling means, reject an invalid window, including empty input.',
        read_json(ROOT / 'submission/idea.json')['lesson'],
    ]
    write_json(OUT / 's2_plan.json', dict(K=5, lessons=lessons, selection_rule='Highest val pass count; ties choose smallest candidate index.',
                                        written_before_measurement=True, mode='mock'))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        jobs = list(pool.map(lambda pair: candidate_job(*pair), enumerate(lessons, 1)))
    winner = max(range(5), key=lambda i: (sum(r['passed'] for r in jobs[i][2]), -i))
    root, config, first = jobs[winner]
    val_b = measure(root, config, 'val_b', 's2_winner_val_b')
    write_json(ROOT / 'results/s2_search.json', dict(
        K=5, mode='mock', selection_rule='Highest val pass count; ties choose smallest candidate index.',
        candidates=[dict(candidate=i+1, **summarize(job[2])) for i, job in enumerate(jobs)],
        selected=winner+1, selected_val_b=summarize(val_b), simulation=simulate(),
        interpretation='Selection uses val and makes its winning score optimistic; val_b is evaluated once after selection. One experiment cannot estimate a population bias.',
        evidence='results/bonus/s2_plan.json and s2_candidate_*.jsonl; each snapshot and separate usage/cache included.'))
    for i, (jobroot, _, _) in enumerate(jobs, 1):
        archive(jobroot, f's2_candidate_{i}')
    runs = [first]
    for index in (2, 3):
        newroot = workspace(f's6_run_{index}')
        newconfig = newroot / 'candidates/winner'
        shutil.copytree(config, newconfig)
        runs.append(measure(newroot, newconfig, 'val', f's6_run_{index}'))
        archive(newroot, f's6_run_{index}')
    maps = [{r['task_id']: r['passed'] for r in rows} for rows in runs]
    matrix = [[run[tid] for run in maps] for tid in sorted(maps[0])]
    write_json(ROOT / 'results/s6_reliability.json', dict(
        mode='mock', candidate=winner+1, runs=[summarize(r) for r in runs],
        first_run_evidence=f'results/bonus/s2_candidate_{winner+1}.jsonl',
        independent_workspaces=True, fresh_cache_per_repeat=True, **reliability(matrix),
        drift_series=alerts(), alerted_weeks=[r['week'] for r in alerts() if r['alert']],
        limitation='Mock is deterministic: identical pass@3 and pass^3 are expected, not evidence of live-model reliability. Weekly series is illustrative, not production telemetry.'))
    ttl_job()
    core_after = {p: file_hash(ROOT / p) for p in core_before}
    assert core_after == core_before
    write_json(OUT / 'core_integrity.json', dict(before=core_before, after=core_after, unchanged=True))
    print('S1, S2, S6 finished; core evidence unchanged.', flush=True)


if __name__ == '__main__':
    main()
