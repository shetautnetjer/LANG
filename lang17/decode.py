"""Only the evaluator runs this after masked proposals are locked."""
import json
from masked.probe import systems,inputs,outputs
from pathlib import Path
def load():
    agents={};logs={}
    for w in ['arch','bay','snow']:
        d=json.load(open('masked/'+w+'.json'))
        agents[w]={systems[t]:{outputs[t][y]:[v,[inputs[t][x] for x in fields]] for y,(v,fields) in claims.items()} for t,claims in d.items()}
        logs[w]=[]
        for line in open('masked/'+w+'.log'):
            t,changes,out=json.loads(line)
            logs[w].append([systems[t],{inputs[t][x]:v for x,v in changes.items()},{outputs[t][y]:v for y,v in out.items()}])
    return agents,logs
