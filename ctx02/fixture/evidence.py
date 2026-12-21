def votes(rows):
    return len({x.path for x in rows})  # E

def resolve(rows):
    return 'accept' if votes(rows)>=2 else 'hold'  # F
