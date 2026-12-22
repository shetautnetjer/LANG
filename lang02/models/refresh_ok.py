revision = 0
pending = -1
trusted = -1

def begin_read():
    global pending
    pending = revision

def amend():
    global revision, trusted
    if revision == 0:
        revision = 1
        trusted = -1

def publish():
    global trusted, pending
    if pending==revision:
        trusted = pending
        pending = -1

def discard():
    global pending
    if pending != revision:
        pending = -1

def fresh() -> bool:
    return trusted == -1 or trusted == revision
