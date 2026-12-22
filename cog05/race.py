"""One request at a time. Inside each request allow two real LANG processes."""
import argparse
import copy
import importlib
import json
import os
from pathlib import Path
import random
import resource
import subprocess as sp
import tempfile
import time
from workflow import generate, require, text, oracle, digest, features, closure

LANG = Path(os.environ.get("LANG_EXE","../lang04/persistent")).resolve()
HOST = os.environ.get("EXE","adi-harness")


def board(revision,early):
    # One decision call in either arm. The coordinator holds the second ticket
    # until the first check fails if speculation is off.
    jobs = [dict(id="inspect",needs=[],cost=1,score=1),
            dict(id="propose",needs=[],cost=1,score=0)]
    snapshot = dict(revision=revision,goal="validate release",budget=2,
                    workers=1+int(early),jobs=jobs)
    req = dict(kind="EXPLICIT_TASK",raw_text="Check release preconditions",
               attachments=dict(work_board=snapshot))
    out = json.loads(sp.check_output([HOST,"turn","--no-identity","--max-llm-calls","0"],
                                     input=json.dumps(req).encode(),timeout=15))
    r = out['result']
    require(out['ok'] and not r['external_actions'] and r['cost']['llm_calls']==0,'authority')
    plan = r['work_plan']
    require(plan['status']=='dispatch' and plan['selected']==(['inspect','propose'] if early
            else ['inspect']), 'unexpected dispatch')
    return 'propose' in plan['selected']


def start(path,model):
    path.write_text(model)
    return sp.Popen([LANG,'fresh',path],stdout=sp.PIPE,stderr=sp.PIPE)


def finish(p):
    try:
        data,err = p.communicate(timeout=30)
    except sp.TimeoutExpired:
        p.kill()
        p.communicate()
        raise
    require(p.returncode in (0,12),str(err[:250]))
    r = json.loads(data)
    require(r['failed']==int(p.returncode==12),'inconsistent LANG')
    return [r['failed'], r['checked'], r['trace']]


def cpu():
    c = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.process_time_ns()/1e6+1000*(c.ru_utime+c.ru_stime)


def choose(c,policy,net):
    if callable(policy):
        return policy(c)
    if policy=='boros':
        from boros import portable
        return portable.predict(net,[features(c)])[0][0] > 0
    if policy=='closure':
        return not set(c['required']).issubset(closure(c,c['gate']))
    require(policy in ('wait','eager'),'policy')
    return policy=='eager'


def trial(row,policy,propose,folder,net=None):
    c = row['case']
    cost = cpu()
    t = time.perf_counter_ns()
    early = choose(c,policy,net)
    route_us = (time.perf_counter_ns()-t)/1000
    revision = digest(c)
    require(revision==row['id'],'stale input')
    launch = board(revision,early)
    original = start(folder/'review.aya',text(c,c['gate']))
    def branch():
        gate = propose(copy.deepcopy(c))
        return gate, start(folder/'repair.aya',text(c,gate))
    gate = patch = None
    try:
        if launch:
            gate,patch = branch()
        base = finish(original)
        if base[0] and patch is None:
            gate,patch = branch()
        check = None if patch is None else finish(patch)
    finally:
        for p in (original,patch):
            if p is not None and p.poll() is None:
                p.kill()
                p.communicate()
    bad, count = oracle(c,gate)
    require(bad==bool(base[0]),'original verdict mismatch')
    if check is not None:
        require(check==[0,count,[]],'unsafe or incomplete candidate')
    require(digest(c)==revision and (not bad or check is not None),'no evidence')
    status = 'repair' if bad else ('discard' if launch else 'keep')
    wall = (time.perf_counter_ns()-t)/1e6
    return dict(policy=policy.__name__ if callable(policy) else policy,early=early,wall=round(wall,4),cpu=round(cpu()-cost,4),
                route_us=round(route_us,3),status=status,original=base,patch=check,gate=gate)


def collect(rows,live,net=None):
    workers = {x:importlib.import_module('workers.'+x).propose for x in {r['worker'] for r in rows}}
    test = rows[0]['family']=='layers'
    rng = random.Random(5000+int(test)+2*int(live))
    events = [[] for _ in rows]
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for repeat in range(3 if live or not test else 5):
            ids = list(range(len(rows)))
            rng.shuffle(ids)
            for i in ids:
                row = rows[i]
                order = ['wait','closure','boros'] if live else ['wait','eager']
                shift = (i+repeat)%len(order)
                for policy in order[shift:]+order[:shift]:
                    e = trial(row,policy,workers[row['worker']],folder,net)
                    events[i].append(e)
    return [dict(**r,runs=e) for r,e in zip(rows,events,strict=True)]


if __name__=='__main__':
    import sys
    require(sys.argv[1:]==['train'],'use run_test.py for held-out cases')
    print(json.dumps(collect(generate(False),False),separators=(',',':')))
