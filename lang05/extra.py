from pathlib import Path
import sys, tempfile,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lang04'))
from suite import work
with tempfile.TemporaryDirectory() as d:
    for family,n in [('join',14),('refresh',13),('delivery',14),('launch',11),('launch',15),('launch',17)]:
        for row in work(family,n,3,Path(d)):
            print(json.dumps(row,separators=(',',':')),flush=True)
