def eligible(r):
    return r.active and r.graph_ok  # G

def retry(response):
    return response.code==503  # H

def reserve(n):
    return n<32767  # I

def export(r):
    return r.score  # J
