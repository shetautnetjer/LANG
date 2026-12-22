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
        duplicate = 0

def confirm():
    global ack
    if applied == 1:
        ack = 1

def once() -> bool:
    return duplicate == 0
