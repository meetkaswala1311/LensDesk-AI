"""Slide and media input for 64-bit Windows."""
import ctypes as c
from collections import deque
import os

class Keyboard(c.Structure):
    _fields_=[('vk',c.c_uint16),('scan',c.c_uint16),('flags',c.c_uint32),
              ('time',c.c_uint32),('extra',c.c_uint64)]

class Payload(c.Union):
    _fields_=[('keyboard',Keyboard),('storage',c.c_byte*32)]

class Input(c.Structure):
    _fields_=[('kind',c.c_uint32),('payload',Payload)]

def send_key(win,vk):
    scan=win.MapVirtualKeyW(vk,0)
    pair=(Input*2)()
    for packet,flags in zip(pair,(1,3)):
        packet.kind=1
        packet.payload.keyboard=Keyboard(vk,scan,flags,0,0)
    count=win.SendInput(2,pair,c.sizeof(Input))
    if count!=2:
        if count==1:
            win.SendInput(1,c.byref(pair[1]),c.sizeof(Input))
        raise OSError('Windows blocked the key. Run both apps normally and retry.')

def own_window(win):
    pid=c.c_uint32()
    fg=win.GetForegroundWindow
    fg.restype=c.c_void_p
    hwnd=fg()
    if not hwnd: return True
    win.GetWindowThreadProcessId(c.c_void_p(hwnd),c.byref(pid))
    return pid.value in (0,os.getpid())

class Remote:
    def __init__(self):
        self.path=deque()
        self.last_seen=None
        self.pose=''
        self.blocked=False
        self.cool=0
        self.start=0
        self.y=None
        self.last_volume=0
        self.release=None

    def update(self,profile,g,center,t):
        if g=='No hand' or center is None:
            if self.last_seen is not None and t-self.last_seen>.18:
                self.path.clear()
                self.pose=''
                self.blocked=False
            return
        if self.last_seen is not None and t-self.last_seen>.35:
            self.path.clear()
            self.pose=''
            self.blocked=False
        self.last_seen=t
        x,y=center
        if g!=self.pose:
            self.latched=False
            self.pose=g
            self.start=t
            self.y=y
        age=t-self.start
        if g=='Fist' and age>.35: return ('stop',)
        if g!='Palm':
            if self.release is None: self.release=t
            if t-self.release>.15:
                self.blocked=False
                self.path.clear()
        else:
            self.release=None
        if t<self.cool: return
        if g=='Palm' and not self.blocked:
            self.path.append((t,x,y))
            while self.path and t-self.path[0][0]>.86: self.path.popleft()
            for then,a,b in self.path:
                if t-then>=.075 and abs(x-a)>=.145 and abs(y-b)<.19:
                    self.path.clear()
                    self.blocked=True
                    self.cool=t+.55
                    return ('key',39 if x>a else 37)
        if g=='Two fingers' and profile=='Media' and age>=.08 and t-self.last_volume>=.14:
            if abs(y-self.y)>.04:
                direction=1 if y<self.y else -1
                self.y=y
                self.last_volume=t
                return ('scroll',direction)
        if g in ('Pinch','Point','Two fingers') and age>=.65 and not self.latched:
            if profile=='Slides' and g in ('Point','Two fingers'):
                self.latched=True
                self.cool=t+.55
                return ('key',39 if g=='Point' else 37)
            if profile=='Media' and g=='Pinch':
                self.latched=True
                self.cool=t+.65
                return ('click',)
