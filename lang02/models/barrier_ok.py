w0 = 0
w1 = 0
w2 = 0
w3 = 0
w4 = 0
w5 = 0
w6 = 0
w7 = 0
w8 = 0
w9 = 0
done = 0

def finish_w0():
    global w0
    w0 = 1

def finish_w1():
    global w1
    w1 = 1

def finish_w2():
    global w2
    w2 = 1

def finish_w3():
    global w3
    w3 = 1

def finish_w4():
    global w4
    w4 = 1

def finish_w5():
    global w5
    w5 = 1

def finish_w6():
    global w6
    w6 = 1

def finish_w7():
    global w7
    w7 = 1

def finish_w8():
    global w8
    w8 = 1

def finish_w9():
    global w9
    w9 = 1

def commit():
    global done
    if w0 == 1 and w1 == 1 and w2 == 1 and w3 == 1 and w4 == 1 and w5 == 1 and w6 == 1 and w7 == 1 and w8 == 1 and w9 == 1:
        done = 1

def joined() -> bool:
    return done == 0 or w0 == 1 and w1 == 1 and w2 == 1 and w3 == 1 and w4 == 1 and w5 == 1 and w6 == 1 and w7 == 1 and w8 == 1 and w9 == 1
