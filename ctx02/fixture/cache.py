def key(r):
    return (r.source,r.compiler)  # C

def reusable(a,b):
    return a.verified and key(a)==key(b)  # D
