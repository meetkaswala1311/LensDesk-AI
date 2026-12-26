from controls import Pointer
from math import dist, degrees, atan2
import time
import cv2 as cv
import numpy as np
import mediapipe as mp

mint=(184,235,69)
def angle(a,b,c):
    return abs((degrees(atan2(a[1]-b[1],a[0]-b[0])-atan2(c[1]-b[1],c[0]-b[0]))+180)%360-180)

def classify(p):
    scale=max(1,dist(p[0],p[9]))
    up=[dist(p[i],p[0])>dist(p[i-2],p[0])+scale*.21 for i in (8,12,16,20)]
    if all(up): return 'Palm'
    if dist(p[4],p[8])<.31*scale and dist(p[8],p[0])>scale: return 'Pinch'
    if up==[True,False,False,False]: return 'Point'
    if up==[True,True,False,False]: return 'Two fingers'
    if not any(up): return 'Fist'
    return 'Neutral'

class Tracking:
    def __init__(self):
        self.models={}
        self.reset()
    def reset(self):
        self.prev=None
        self.tip=None
        self.center=None
        self.pointer=Pointer()
        self.count=0
        self.stage='Start upright'
        self.start=None
        self.closed=None
        self.last=''
        self.since=0
        self.fired=False
        self.anchor=None
        self.smoothed=None
        self.ready=False
        self.qr=''
        self.motion=0
    def close(self):
        for m in self.models.values():
            if hasattr(m,'close'): m.close()
        self.models.clear()
    def action(self,g,x,y,t):
        return self.pointer.update(g,x,y,t)
    def process(self,f,mode,draw=True,threshold=3):
        t=time.monotonic()
        h,w=f.shape[:2]
        event=None
        if mode=='Studio': return 'Live preview',None
        if mode=='QR reader':
            if mode not in self.models: self.models[mode]=cv.QRCodeDetector()
            code,pts,_=self.models[mode].detectAndDecode(f)
            if pts is not None: cv.polylines(f,[pts.astype('int32')],True,mint,3)
            if code: self.qr=code
            return self.qr or 'Show a QR code',None
        if mode=='Motion':
            gray=cv.GaussianBlur(cv.cvtColor(f,cv.COLOR_BGR2GRAY),(15,15),0)
            self.motion=0
            if self.prev is not None:
                mask=cv.absdiff(self.prev,gray)>22
                self.motion=100*mask.mean()
                if self.motion>=threshold:
                    x,y,b,d=cv.boundingRect(mask.astype('uint8'))
                    cv.rectangle(f,(x,y),(x+b,y+d),mint,2)
                    event=('motion',)
            self.prev=gray
            return f'{self.motion:.1f}% of frame changed',event
        rgb=cv.cvtColor(f,cv.COLOR_BGR2RGB)
        s=mp.solutions
        def points(obj):
            return [(int(i.x*w),int(i.y*h)) for i in obj.landmark]
        if mode in ('Hands','Air canvas','Desktop'):
            if 'hand' not in self.models: self.models['hand']=s.hands.Hands(max_num_hands=1,model_complexity=1,min_detection_confidence=.7,min_tracking_confidence=.65)
            result=self.models['hand'].process(rgb)
            self.tip=None
            self.center=None
            g='No hand'
            if result.multi_hand_landmarks:
                obj=result.multi_hand_landmarks[0]
                p=points(obj)
                g=classify(p)
                x,y=p[8]
                self.tip=(x,y)
                self.center=tuple(sum(p[i][j] for i in (0,5,9,13,17))/(5*n) for j,n in enumerate((w,h)))
                if draw: s.drawing_utils.draw_landmarks(f,obj,s.hands.HAND_CONNECTIONS)
                cv.circle(f,(x,y),9,mint,-1)
                if mode=='Desktop': event=self.action(g,x/w,y/h,t)
            else:
                self.pointer.clear()
            return g,event
        if mode=='Blink counter':
            if mode not in self.models: self.models[mode]=s.face_mesh.FaceMesh(max_num_faces=1)
            r=self.models[mode].process(rgb)
            if not r.multi_face_landmarks:
                self.closed=None
                return 'Face out of view',None
            p=points(r.multi_face_landmarks[0])
            ratios=[]
            for a,b,c,d in [(33,133,159,145),(362,263,386,374)]:
                ratios.append(dist(p[c],p[d])/max(dist(p[a],p[b]),1))
                if draw:
                    for i in (a,b,c,d): cv.circle(f,p[i],2,mint,-1)
            if np.mean(ratios)<.18:
                self.closed=self.closed or t
            elif self.closed is not None:
                if .045<t-self.closed<.8: self.count+=1
                self.closed=None
            return f'{self.count} blinks   /   '+('Closed' if self.closed else 'Open'),None
        if mode not in self.models: self.models[mode]=s.pose.Pose(model_complexity=1)
        r=self.models[mode].process(rgb)
        obj=r.pose_landmarks
        if obj:
            if draw: s.drawing_utils.draw_landmarks(f,obj,s.pose.POSE_CONNECTIONS)
            p=points(obj)
            side=max((0,1),key=lambda j:min(obj.landmark[i+j].visibility for i in (23,25,27)))
            if min(obj.landmark[i+side].visibility for i in (23,25,27))>.55:
                knee=angle(*(p[i+side] for i in (23,25,27)))
                if knee>158:
                    if self.stage=='Down': self.count+=1
                    self.stage='Up'
                if knee<106 and self.stage=='Up': self.stage='Down'
                return f'{self.count} squats   /   {self.stage}   /   {knee:.0f} degrees',None
        self.stage='Start upright'
        return 'Show hip, knee and ankle',None

def effect(f,name):
    if name=='Mono': return cv.cvtColor(cv.cvtColor(f,cv.COLOR_BGR2GRAY),cv.COLOR_GRAY2BGR)
    if name=='Edges': return cv.cvtColor(cv.Canny(f,60,150),cv.COLOR_GRAY2BGR)
    if name=='Warm': return cv.transform(f,np.diag([.83,1,1.14]))
    if name=='Blur faces':
        if not hasattr(effect,'detector'):
            effect.detector=cv.CascadeClassifier(cv.data.haarcascades+'haarcascade_frontalface_default.xml')
        for x,y,w,h in effect.detector.detectMultiScale(cv.cvtColor(f,cv.COLOR_BGR2GRAY),1.15,5):
            f[y:y+h,x:x+w]=cv.GaussianBlur(f[y:y+h,x:x+w],(71,71),20)
    return f

def crop_zoom(f,z):
    if z<=1: return f
    h,w=f.shape[:2]
    ch,cw=round(h/z),round(w/z)
    y,x=(h-ch)//2,(w-cw)//2
    return cv.resize(f[y:y+ch,x:x+cw],(w,h),interpolation=cv.INTER_LINEAR)

def document(f):
    gray=cv.cvtColor(f,cv.COLOR_BGR2GRAY)
    mask=cv.adaptiveThreshold(gray,255,cv.ADAPTIVE_THRESH_GAUSSIAN_C,cv.THRESH_BINARY,31,11)
    return cv.cvtColor(mask,cv.COLOR_GRAY2BGR)
