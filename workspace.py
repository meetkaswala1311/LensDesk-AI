from remote import Remote,own_window
import tkinter as tk
from tkinter import ttk
import time
import cv2 as cv
from creative import Drawing,Practice,TOOLS,COLORS,adjust,look,guides
from controls import PROFILES,route,dispatch,GestureCheck
from tkinter import messagebox

class Workspace:
    def build_tools(self,button,check,label):
        self.checkup=None
        self.checkbar=tk.Frame(self.extra,bg='#0b1017')
        self.runcheck=button(self.checkbar,'Start 100 trials',self.start_check)
        self.runcheck.pack(side='left')
        button(self.checkbar,'End and show score',self.end_check).pack(side='left',padx=4)
        self.art=Drawing()
        self.target=Practice()
        self.lost=None
        self.action_hint=''
        self.until=0
        self.grid=tk.BooleanVar()
        self.peaking=tk.BooleanVar()
        def box(parent,choices,width,fn=None):
            b=ttk.Combobox(parent,values=choices,state='readonly',width=width)
            b.current(0)
            if fn: b.bind('<<ComboboxSelected>>',lambda e:fn())
            b.pack(side='left',padx=3,pady=2)
            return b
        def strip(parent):
            return tk.Frame(parent,bg='#0b1017')
        self.paintbar=strip(self.extra)
        first=strip(self.paintbar)
        first.pack(fill='x')
        self.tool=box(first,TOOLS,10,self.art.end)
        self.ink=box(first,list(COLORS),8,self.art.end)
        self.width=box(first,['6 px','2 px','4 px','10 px','16 px','24 px'],6,self.art.end)
        self.back=box(first,['Camera','Paper','Slate'],9)
        self.trigger=box(first,['Point','Pinch','Mouse only'],11,self.art.end)
        second=strip(self.paintbar)
        second.pack(fill='x')
        for op in ['Undo','Redo','Clear']:
            button(second,op,lambda o=op:self.art.edit(o)).pack(side='left',padx=2)
        button(second,'Save drawing PNG',self.export_art).pack(side='left',padx=2)
        self.view.bind('<ButtonPress-1>',lambda e:self.pen(e,True))
        self.view.bind('<B1-Motion>',lambda e:self.pen(e,False))
        self.view.bind('<ButtonRelease-1>',lambda e:self.art.end())
        self.remote=Remote()
        self.pending=None
        self.testkey=button(self.extra,'Test key in 5s',self.test_remote)
        self.deskbar=strip(self.extra)
        self.profile=box(self.deskbar,PROFILES,10,self.change_profile)
        self.speed=box(self.deskbar,['Balanced','Steady','Fast'],9,self.disarm)
        self.clicktype=box(self.deskbar,['Left','Right','Double'],8,self.disarm)
        self.adjustbar=strip(self.extra)
        self.light=tk.IntVar()
        self.contrast=tk.IntVar(value=100)
        for key,title,lo,hi in [(self.light,'Brightness',-80,80),(self.contrast,'Contrast',50,180)]:
            tk.Scale(self.adjustbar,from_=lo,to=hi,orient='horizontal',length=138,label=title,
                     variable=key,bg='#0b1017',fg='white',troughcolor='#243447',highlightthickness=0).pack(side='left')
        check(self.adjustbar,'Grid',self.grid).pack(side='left')
        check(self.adjustbar,'Edges guide',self.peaking).pack(side='left')
        button(self.adjustbar,'Default',self.defaults).pack(side='left')
    def start_check(self):
        if self.cap is None: return self.notice.config(text='Start camera first')
        self.checkup=GestureCheck()
        self.runcheck.config(text='Restart test')
    def end_check(self):
        if not self.checkup: return
        self.checkup.paused=True
        messagebox.showinfo('Gesture check',self.checkup.detail()+'\n\nThis measures prompted gestures for this session only.')
    def defaults(self):
        self.light.set(0)
        self.contrast.set(100)
        self.grid.set(False)
        self.peaking.set(False)
        self.filter.current(0)
        self.zoom.current(0)
    def change_profile(self):
        self.disarm()
        self.engine.pointer.clear()
        self.lost=None
        self.until=0
        mode=self.profile.get()
        self.testkey.pack_forget()
        if mode in ('Slides','Media'): self.testkey.pack(side='left',padx=4)
        self.clicktype.configure(state='readonly' if mode=='Pointer' else 'disabled')
        self.armbtn.configure(state='disabled' if mode=='Practice' else 'normal')
        self.help.configure(text={
          'Practice':'Aim the cross at the ring. Point steadily, then pinch and hold briefly. Reset clears your score. No Windows actions.',
          'Pointer':'Point to move. Pinch after pointing for the selected click. Slide two fingers vertically to scroll. Hold a fist or press Esc to stop.',
          'Slides':'Enable, then Alt+Tab to the slideshow. Hold one finger for next or two for previous (0.65 s). Relax between actions. Palm swipes also work. Test sends Right after 5 s.',
          'Media':'Hold a pinch for 0.65 s to play/pause. Move two fingers up/down for volume. Swipe an open palm to skip tracks. Test sends Play/Pause after 5 s.'
        }[mode])
    def pen(self,event,start):
        if self.mode!='Air canvas' or self.photo is None or self.art.layer is None: return
        if start: self.art.end()
        elif not self.art.mouse: return
        w,h=self.preview.width(),self.preview.height()
        x=(event.x-(self.view.winfo_width()-w)/2)/w
        y=(event.y-(self.view.winfo_height()-h)/2)/h
        if 0<=x<=1 and 0<=y<=1:
            a,b=self.art.layer.shape[:2]
            self.art.stroke((x*b,y*a),*self.style(),mouse=True)
        else: self.art.end()
    def style(self):
        return self.tool.get(),self.ink.get(),int(self.width.get().split()[0])
    def export_art(self):
        if self.art.layer is None: return self.notice.config(text='Start Air canvas first')
        try:
            path=self.path('.png')
            ok,encoded=cv.imencode('.png',self.art.layer)
            if not ok: raise OSError('PNG encoding failed')
            path.write_bytes(encoded.tobytes())
            self.notice.config(text='Transparent drawing saved  /  '+path.name)
        except (OSError,cv.error) as exc: self.notice.config(text=str(exc))
    def compose(self,f,text,event,t,win):
        if self.mode=='Hands' and self.checkup:
            done=self.checkup.paused
            text=self.checkup.update(text,t)
            if not done and self.checkup.paused: self.notice.config(text='Test complete. Select End and show score for details.')
        if self.mode=='Studio': f=adjust(f,self.light.get(),self.contrast.get())
        style=self.filter.get()
        f=look(f,style,self.engine.models)
        if self.mode=='Air canvas':
            self.art.size(f)
            point=self.engine.tip if text==self.trigger.get() else None
            self.art.air(point,*self.style())
            f=self.art.render(f,self.back.get())
            if self.back.get()!='Camera' and self.engine.tip and self.trigger.get()!='Mouse only':
                cv.circle(f,self.engine.tip,9,(95,140,255),2)
            text=f'{text}   /   {self.tool.get()}   /   {self.ink.get()}'
        if self.mode=='Desktop':
            profile=self.profile.get()
            if profile in ('Slides','Media'):
                event=self.remote.update(profile,text,self.engine.center,t)
            if text=='No hand':
                if self.lost is None: self.lost=t
                if self.armed and t-self.lost>(2 if profile=='Pointer' else 60):
                    self.disarm()
                    self.notice.config(text='Control stopped after losing sight of the hand.')
            else: self.lost=None
            if profile=='Practice':
                text+='   /   '+self.target.paint(f,event)
            else:
                action=route(profile,event,self.clicktype.get())
                if self.armed:
                    if win.GetAsyncKeyState(27)&0x8001 or t-self.last>2 or action==('stop',):
                        self.disarm()
                        self.notice.config(text='Control stopped. Enable again when ready.')
                    elif action:
                        if profile=='Slides' and own_window(win):
                            self.notice.config(text='Switch to your slideshow with Alt+Tab, then repeat the gesture.')
                        else:
                            try:
                                dispatch(win,action)
                                if action[0]=='key': self.notice.config(text='Windows accepted the key. Esc stops control.')
                            except OSError as err:
                                self.disarm()
                                self.notice.config(text=str(err))
                if action and action[0]!='move':
                    self.until=t+.8
                    self.action_hint={'key':{37:'Previous',39:'Next',176:'Next track',177:'Previous track',179:'Play / pause',174:'Volume down',175:'Volume up'}.get(action[-1],'Key')}.get(action[0],action[0])
                if t<self.until: text+='   /   '+self.action_hint
                if not self.armed: text='Preview   /   '+text
        return f,text
