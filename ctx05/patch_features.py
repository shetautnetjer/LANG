"""Generic post-hoc ablation. No outcome-specific token dictionary."""
import hashlib, re

def encode(patch):
    vector = dict.fromkeys(['h'+str(i) for i in range(32)],0)
    for line in patch:
        if not line.startswith(('+','-')) or line.startswith(('+++','---')):
            continue
        for token in re.findall(r'[A-Za-z_]+|[0-9]+|[^\w\s]',line[1:]):
            index=hashlib.sha256((line[0]+token).encode()).digest()[0] % len(vector)
            vector['h'+str(index)] += 1
    return vector
