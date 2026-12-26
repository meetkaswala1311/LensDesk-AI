import cv2 as cv
import numpy as np
from math import dist

COLORS={'Mint':(184,235,69),'Sky':(255,166,52),'Gold':(40,206,255),'Coral':(103,93,255),
        'Violet':(254,122,172),'White':(255,255,255),'Black':(15,15,15)}
TOOLS=['Pen','Eraser','Line','Rectangle','Ellipse']
class Drawing:
    def __init__(self):
        self.layer=None
        self.history=[]
        self.future=[]
        self.active=False
        self.mouse=False
        self.smoothed=None
        self.hold=0
    def size(self,frame):
        h,w=frame.shape[:2]
        if self.layer is None:
            self.layer=np.zeros((h,w,4),np.uint8)
        elif self.layer.shape[:2]!=(h,w):
            self.end()
            self.layer=cv.resize(self.layer,(w,h),interpolation=cv.INTER_NEAREST)
            self.history.clear()
            self.future.clear()
    def mark(self):
        self.history.append(cv.imencode('.png',self.layer,[cv.IMWRITE_PNG_COMPRESSION,1])[1])
        del self.history[:-30]
        self.future.clear()
    def edit(self,op):
        self.end()
        if self.layer is None: return
        if op=='Clear':
            self.mark()
            self.layer.fill(0)
            return
        a,b=(self.history,self.future) if op=='Undo' else (self.future,self.history)
        if a:
            b.append(cv.imencode('.png',self.layer,[cv.IMWRITE_PNG_COMPRESSION,1])[1])
            self.layer=cv.imdecode(a.pop(),cv.IMREAD_UNCHANGED)
    def end(self):
        self.active=self.mouse=False
        self.smoothed=None
        self.hold=0
        self.base=None
    def stroke(self,p,tool,color,width,mouse=False):
        if self.layer is None: return
        h,w=self.layer.shape[:2]
        p=(int(max(0,min(w-1,p[0]))),int(max(0,min(h-1,p[1]))))
        if not self.active:
            self.mark()
            self.active=True
            self.mouse=mouse
            self.initial=self.last=p
            self.base=self.layer.copy() if tool in TOOLS[2:] else None
            self.style=tool,color,width
        tool,color,width=self.style
        ink=(*COLORS[color],255)
        if tool in TOOLS[:2]:
            if tool=='Eraser':
                ink=(0,0,0,0)
                width=max(20,width*3)
            cv.line(self.layer,self.last,p,ink,width)
        else:
            self.layer[:]=self.base
            a,b=self.initial
            x,y=p
            if tool=='Line': cv.line(self.layer,self.initial,p,ink,width)
            elif tool=='Rectangle': cv.rectangle(self.layer,self.initial,p,ink,width)
            else: cv.ellipse(self.layer,((a+x)//2,(b+y)//2),(abs(x-a)//2,abs(y-b)//2),0,0,360,ink,width)
        self.last=p
    def air(self,point,tool,color,width):
        if self.mouse: return
        if point is None:
            self.end()
            return
        if self.smoothed is not None and dist(point,self.smoothed)>self.layer.shape[1]*.19:
            self.end()
        self.hold+=1
        prev=self.smoothed or point
        alpha=min(.88,.28+dist(prev,point)/80)
        self.smoothed=tuple(round(a+(b-a)*alpha) for a,b in zip(prev,point))
        if self.hold>=2: self.stroke(self.smoothed,tool,color,width)
    def render(self,frame,back):
        if back=='Paper': frame[:]=248
        if back=='Slate': frame[:]=(39,29,21)
        cv.copyTo(self.layer[:,:,:3].copy(),self.layer[:,:,3],frame)
        return frame

def adjust(f,light,contrast):
    if not light and contrast==100: return f
    a=contrast/100
    return cv.addWeighted(f,a,f,0,128*(1-a)+light)

def look(f,style,models):
    if style=='Low light':
        lab=cv.cvtColor(f,cv.COLOR_BGR2LAB)
        lab[:,:,0]=cv.createCLAHE(2.5,(8,8)).apply(lab[:,:,0])
        return cv.cvtColor(lab,cv.COLOR_LAB2BGR)
    if style=='Sketch':
        gray=cv.cvtColor(f,cv.COLOR_BGR2GRAY)
        return cv.cvtColor(cv.divide(gray,cv.GaussianBlur(gray,(21,21),0),scale=255),cv.COLOR_GRAY2BGR)
    if style=='Portrait':
        if 'seg' not in models:
            import mediapipe as mp
            models['seg']=mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)
        mask=models['seg'].process(cv.cvtColor(f,cv.COLOR_BGR2RGB)).segmentation_mask
        alpha=cv.GaussianBlur(np.clip((mask-.15)*1.6,0,1),(11,11),0)[:,:,None]
        blur=cv.GaussianBlur(f,(35,35),0)
        return (f*alpha+blur*(1-alpha)).astype(np.uint8)
    return f

def guides(f,grid,peaking):
    if not (grid or peaking): return f
    g=f.copy()
    h,w=g.shape[:2]
    if peaking:
        g[cv.Canny(g,100,200)>0]=(35,255,130)
    if grid:
        for i in (1,2):
            cv.line(g,(0,h*i//3),(w-1,h*i//3),(185,185,185),1)
            cv.line(g,(w*i//3,0),(w*i//3,h-1),(185,185,185),1)
    return g

def mapped(v):
    return min(.998,max(.002,(v-.12)/.76))

class Practice:
    targets=[(.5,.5),(.22,.28),(.77,.69),(.27,.77),(.8,.27)]
    def __init__(self):
        self.hits=self.total=0
        self.cursor=None
    def paint(self,f,event):
        h,w=f.shape[:2]
        if event and event[0]=='move':
            self.cursor=tuple(mapped(x) for x in event[1:])
        def xy(p): return round(p[0]*w),round(p[1]*h)
        target=xy(self.targets[self.hits%len(self.targets)])
        radius=round(min(w,h)*.08)
        if self.cursor:
            cursor=xy(self.cursor)
            cv.drawMarker(f,cursor,(255,235,55),cv.MARKER_CROSS,24,3)
            if event and event[0]=='click':
                self.total+=1
                if dist(cursor,target)<=radius: self.hits+=1
                target=xy(self.targets[self.hits%len(self.targets)])
        cv.circle(f,target,radius,(30,200,255),3)
        pct=f'{100*self.hits/self.total:.1f}%' if self.total else 'no clicks yet'
        return f'Target hits {self.hits}/{self.total}   {pct}'
