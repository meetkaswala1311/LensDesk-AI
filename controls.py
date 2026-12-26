from remote import send_key
from math import dist
from creative import mapped

PROFILES=['Practice','Pointer','Slides','Media']
def route(profile,event,button):
    if not event or profile=='Practice': return None
    k=event[0]
    if k=='stop': return event
    if profile=='Pointer':
        if k=='click': return (button,)
        if k in ('move','scroll'): return event
    if profile=='Slides' and k=='key': return event
    if profile=='Media':
        if k=='key': return ('key',176 if event[1]==39 else 177)
        if k=='scroll': return ('key',175 if event[1]>0 else 174)
        if k=='click': return ('key',179)

def dispatch(win,event):
    k=event[0]
    if k=='move':
        win.SetCursorPos(*(round(mapped(v)*(win.GetSystemMetrics(i)-1)) for i,v in enumerate(event[1:])))
    if k in ('Left','Right','Double'):
        for _ in range(2 if k=='Double' else 1):
            for flag in ((8,16) if k=='Right' else (2,4)): win.mouse_event(flag,0,0,0,0)
    if k=='scroll': win.mouse_event(2048,0,0,120*event[1],0)
    if k=='key':
        send_key(win,event[1])

class Pointer:
    def __init__(self):
        self.speed='Balanced'
        self.clear()
    def clear(self):
        self.gesture=''
        self.ready=False
        self.xy=None
        self.since=0
        self.click_time=-100
        self.fired=False
        self.scroll_time=-100
    def update(self,g,x,y,t):
        if g!=self.gesture:
            self.gesture=g
            self.since=t
            self.fired=False
            self.anchor=(x,y)
        age=t-self.since
        if g=='Point':
            if age>=.09: self.ready=True
            if self.xy is None: self.xy=(x,y)
            delta=dist(self.xy,(x,y))
            factor={'Steady':.14,'Balanced':.31,'Fast':.62}[self.speed]
            alpha=min(.92,factor+delta*2.2)
            if delta>.003: self.xy=tuple(a+(b-a)*alpha for a,b in zip(self.xy,(x,y)))
            if self.ready: return ('move',*self.xy)
        elif g=='Pinch':
            if self.ready and age>=.12 and t-self.click_time>.45:
                self.ready=False
                self.click_time=t
                return ('click',)
        else:
            self.ready=False
            if g=='Two fingers' and age>=.099999 and t-self.scroll_time>.13:
                dy=y-self.anchor[1]
                if abs(dy)>.065:
                    self.anchor=x,y
                    self.scroll_time=t
                    return ('scroll',-1 if dy>0 else 1)
            if g=='Palm' and not self.fired:
                dx=x-self.anchor[0]
                if abs(dx)>.24 and .08<=age<1.2 and abs(y-self.anchor[1])<.22:
                    self.fired=True
                    return ('key',39 if dx>0 else 37)
            if g=='Fist' and age>.35: return ('stop',)

class GestureCheck:
    labels=('Point','Pinch','Palm','Two fingers','Fist')
    def __init__(self,rounds=20):
        self.items=list(self.labels)*rounds
        self.results=[]
        self.started=None
        self.samples=[]
        self.paused=False
    def update(self,g,t):
        if self.paused or len(self.results)==len(self.items): return self.summary()
        if self.started is None: self.started=t
        elapsed=t-self.started
        need=self.items[len(self.results)]
        if elapsed>=1.6: self.samples.append(g)
        if elapsed>=2.4:
            hits=self.samples.count(need)
            ok=len(self.samples)>=3 and hits*2>len(self.samples)
            self.results.append((need,ok))
            self.started=None
            self.samples=[]
            if len(self.results)==len(self.items): self.paused=True
            return self.summary()
        return f'{len(self.results)+1}/{len(self.items)}   Show {need}   |   {"Hold" if elapsed>=1.6 else "Prepare"}   |   Saw {g}'
    def summary(self):
        n=len(self.results)
        k=sum(ok for _,ok in self.results)
        return f'{k}/{n} correct   ({100*k/n:.1f}%)' if n else 'No completed trials'
    def detail(self):
        lines=[self.summary()]
        for name in self.labels:
            data=[ok for label,ok in self.results if label==name]
            if data: lines.append(f'{name}   {sum(data)}/{len(data)}')
        return '\n'.join(lines)
