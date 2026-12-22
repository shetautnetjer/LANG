"""Emit pairs of small specifications. Both frontends are standalone."""
from pathlib import Path
import textwrap
root=Path(__file__).resolve().parent/'models'
root.mkdir(exist_ok=True)

def save(name,aya,py):
    for ext,s in [('aya',aya),('py',py)]:
        (root/(name+'.'+ext)).write_text(textwrap.dedent(s).strip()+'\n')

for broken in (False,True):
    tag='_bug' if broken else '_ok'
    check='pending!=-1' if broken else 'pending==revision'
    save('refresh'+tag,f"""
    state revision=0 pending=-1 trusted=-1
    step begin_read * -> pending=revision
    step amend revision==0 -> revision=1 trusted=-1
    step publish {check} -> trusted=pending pending=-1
    step discard pending!=revision -> pending=-1
    invariant fresh trusted==-1 | trusted==revision
    """,f"""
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
        if {check}:
            trusted = pending
            pending = -1

    def discard():
        global pending
        if pending != revision:
            pending = -1

    def fresh() -> bool:
        return trusted == -1 or trusted == revision
    """)
    save('mutex'+tag,f"""
    state a=0 b=0
    step enter_a b==0 -> a=1
    step enter_b {'*' if broken else 'a==0'} -> b=1
    step exit_a * -> a=0
    step exit_b * -> b=0
    invariant exclusive a==0 | b==0
    """,f"""
    a = 0
    b = 0

    def enter_a():
        global a
        if b == 0:
            a = 1

    def enter_b():
        global b
        if {'True' if broken else 'a == 0'}:
            b = 1

    def exit_a():
        global a
        a = 0

    def exit_b():
        global b
        b = 0

    def exclusive() -> bool:
        return a == 0 or b == 0
    """)
    save('delivery'+tag,f"""
    state sent=0 applied=0 ack=0 duplicate=0
    step transmit * -> sent=1
    step receive sent==1 & applied==0 -> applied=1
    step retry sent==1 & applied==1 & ack==0 -> duplicate={int(broken)}
    step confirm applied==1 -> ack=1
    invariant once duplicate==0
    """,f"""
    sent = 0
    applied = 0
    ack = 0
    duplicate = 0

    def transmit():
        global sent
        sent = 1

    def receive():
        global applied
        if sent == 1 and applied == 0:
            applied = 1

    def retry():
        global duplicate
        if sent == 1 and applied == 1 and ack == 0:
            duplicate = {int(broken)}

    def confirm():
        global ack
        if applied == 1:
            ack = 1

    def once() -> bool:
        return duplicate == 0
    """)
    names=['w'+str(i) for i in range(10)]
    needed=names[:-1] if broken else names
    aya='state '+' '.join(x+'=0' for x in names)+' done=0\n'
    py=''.join(x+' = 0\n' for x in names)+'done = 0\n'
    for x in names:
        aya+=f'step finish_{x} * -> {x}=1\n'
        py+=f'\ndef finish_{x}():\n    global {x}\n    {x} = 1\n'
    aya+='step commit '+' & '.join(x+'==1' for x in needed)+' -> done=1\n'
    aya+='invariant joined done==0 | '+' & '.join(x+'==1' for x in names)
    py+='\ndef commit():\n    global done\n    if '+' and '.join(x+' == 1' for x in needed)+':\n        done = 1\n'
    py+='\ndef joined() -> bool:\n    return done == 0 or '+' and '.join(x+' == 1' for x in names)
    save('barrier'+tag,aya,py)
