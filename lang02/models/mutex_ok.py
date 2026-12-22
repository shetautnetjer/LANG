a = 0
b = 0

def enter_a():
    global a
    if b == 0:
        a = 1

def enter_b():
    global b
    if a == 0:
        b = 1

def exit_a():
    global a
    a = 0

def exit_b():
    global b
    b = 0

def exclusive() -> bool:
    return a == 0 or b == 0
