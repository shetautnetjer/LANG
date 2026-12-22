"""CPU-only experiments. Never supply the post-edit trace or target to routing."""
from random import Random

FEATURES = "width touched distance maximum cross zero hits effect net support".split()


def development(domain, j, read):
    """Four development workflows with disjoint local feature names and control paths."""
    a,b,c,d = [(j*3+i+ord(domain))%10 for i in (0, 2, 5, 7)]
    r = read
    if domain == "a":
        ops = (lambda:r(a)+2*r(b), lambda:max(r(b),r(c)), lambda:r(a)*r(d)//7,
               lambda:r(c) if r(a)>5 else r(d),lambda:int(r(d)+r(b)>10),
               lambda:abs(r(c)-r(a)) + r(b)//4)
    elif domain == "b":
        ops = (lambda:r(c)+r(b)*r(d),lambda:r(a)>r(c) and r(b) or 0,
               lambda:(r(a)+r(b)+1)//3,lambda:min(r(a)+r(d),r(c)*2),
               lambda:r(a)%3, lambda:r(b)-r(d) if r(c)%2 else r(a)+1)
    elif domain == "c":
        ops = (lambda:r(a)+r(b)-r(c), lambda:r(b)//2 if r(a)<4 else 3*r(d),
               lambda:(r(a)*r(b))%7,lambda:int(r(d)==r(c)),lambda:r(a)*3,
               lambda:(r(a)+r(b)+r(c)+r(d))//5)
    elif domain == "d":
        ops = (lambda:sorted([r(a),r(b),r(d)])[1],lambda:r(d)*r(c) if r(b)>3 else 0,
               lambda:int(r(c)>3 and r(a)>5),lambda:r(a)+r(d)*5,
               lambda:r(d) if r(b)==0 else r(c)//2,lambda:abs(r(a)-r(b)))
    else:
        raise ValueError(domain)
    return int(ops[j]())


def observe(fn, domain, j, values):
    reads = {}
    def read(i):
        reads[str(i)] = values[i]
        return values[i]
    result=fn(domain,j,read)
    return result, reads


def transitions(domain):
    rng=Random(98390+ord(domain))
    for i in range(256):
        before=[rng.randrange(10) for _ in range(10)]
        after=before.copy()
        for k in rng.sample(range(10), (0,1,1,1,2,2,2,3)[i%8]):
            after[k]=(after[k]+rng.randrange(1,10))%10
        yield i,before,after


def calibrate(fn, domain):
    """Eight fresh contexts, ten interventions per context, all six answers per call."""
    rng=Random(1197+ord(domain))
    stats=[[[0,0] for _ in range(10)] for _ in range(6)]
    def execute(v):
        return [fn(domain,j,v.__getitem__) for j in range(6)]
    for _ in range(8):
        base = [rng.randrange(10) for _ in range(10)]
        y = execute(base)
        for k in range(10):
            other = base.copy()
            other[k] = (base[k]+rng.randrange(1,10))%10
            for j, value in enumerate(execute(other)):
                stats[j][k][0] += int(value!=y[j])
                stats[j][k][1] += min(100,abs(value-y[j]))
    return stats


def features(reads, now, stats):
    pairs=[(v,now[int(k)],stats[int(k)]) for k,v in reads.items() if v!=now[int(k)]]
    steps=[b-a for a,b,_ in pairs]
    return [len(reads),len(pairs),sum(map(abs,steps)),max(map(abs,steps),default=0),
            sum((a>=5)!=(b>=5) for a,b,_ in pairs), sum(min(a,b)==0 for a,b,_ in pairs),
            max((s[0] for _,_,s in pairs),default=0), max((s[1] for _,_,s in pairs),default=0),
            abs(sum(steps)),sum(s[0] for _,_,s in pairs)]


def training():
    for domain in "abcd":
        stats = calibrate(development,domain)
        for i,before,after in transitions(domain):
            for j in range(6):
                prior,seen=observe(development,domain,j,before)
                x=features(seen,after,stats[j])
                target=int(development(domain,j,after.__getitem__)!=prior)
                yield x+[domain+str(i),target]
