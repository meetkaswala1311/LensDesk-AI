from remote import Remote,own_window,send_key
from workspace import Workspace,Practice,guides
import os, time, ctypes, traceback
from pathlib import Path
from datetime import datetime
import tkinter as tk
from tkinter import ttk,messagebox
from PIL import Image,ImageTk
from vision import Tracking,cv,effect,crop_zoom,document
from studio import Studio

tips={
'Studio':'Set brightness and contrast here. Grid and edge guides are preview only. Choose a filter below.',
'Hands':'Try pointing, pinching, two fingers, a palm or a fist. This mode only shows the gesture.',
'Air canvas':'Draw by hand or drag with the mouse. Release your gesture to finish a shape. Clear is undoable. PNG saves only your artwork.',
'Desktop':'Practice first. Enable to control Windows. Point to move, pinch to click, slide two fingers vertically to scroll. Swipe a palm for arrow keys. Hold a fist or press Esc to stop.',
'Blink counter':'Look forward in even lighting. Counts brief eye closures. Estimates only.',
'Squat counter':'Stand sideways with your legs fully visible. Start upright, squat and stand again.',
'Motion':'Keep the camera still. Optional snapshots are limited to one every 3 seconds.',
'QR reader':'Hold the code steady. Mirroring is disabled. Copy the last result using the button below.'}
bg='#0b1017'
panel='#131e29'
fg='#eef5f7'
muted='#9eb1c2'
accent='#62ebc2'
out=Path.home()/'LensDesk'/'Captures'
win=ctypes.windll.user32 if os.name=='nt' else None

class App(Workspace):
    def __init__(self,root):
        self.root=root
        root.title('LensDesk   /   Camera workspace')
        root.geometry('1140x755')
        root.minsize(940,650)
        root.configure(bg=bg)
        self.engine=Tracking()
        self.cap=self.writer=self.photo=None
        self.armed=False
        self.mode='Studio'
        self.mirror=tk.BooleanVar(value=True)
        self.overlay=tk.BooleanVar(value=True)
        self.auto=tk.BooleanVar()
        self.level=tk.IntVar(value=3)
        self.timer=None
        self.clock=tk.BooleanVar()
        self.fps=0
        self.snap=0
        self.buttons={}
        def label(parent,text,size,color=fg,**kw):
            return tk.Label(parent,text=text,bg=parent['bg'],fg=color,font=('Segoe UI',size),anchor='w',**kw)
        def button(parent,text,fn):
            return tk.Button(parent,text=text,command=fn,bg='#213142',fg=fg,activebackground=accent,activeforeground=bg,relief='flat',bd=0,padx=12,pady=8,cursor='hand2',font=('Segoe UI',10,'bold'))
        rail=tk.Frame(root,bg=panel,padx=14,pady=14)
        rail.pack(side='left',fill='y')
        label(rail,'LensDesk',21,accent).pack(fill='x')
        label(rail,'LOCAL CAMERA  /  03',9,muted).pack(fill='x',pady=(0,20))
        for i,name in enumerate(tips,1):
            b=button(rail,f'{i:02}    {name}',lambda n=name:self.select(n))
            b.configure(anchor='w')
            b.pack(fill='x',pady=3)
            self.buttons[name]=b
        button(rail,'Open captures',self.folder).pack(side='bottom',fill='x')
        self.status=label(rail,'Camera off',10,muted,wraplength=155,justify='left')
        self.status.pack(side='bottom',pady=10)
        main=tk.Frame(root,bg=bg,padx=20,pady=14)
        main.pack(fill='both',expand=True)
        def row():
            r=tk.Frame(main,bg=bg)
            r.pack(fill='x',pady=4)
            return r
        top=row()
        self.title=label(top,'Studio',19)
        self.title.pack(side='left')
        self.voicebutton=button(top,'Speech studio',lambda:self.studio.show())
        self.voicebutton.config(bg=accent,fg=bg)
        self.voicebutton.pack(side='right',padx=6)
        self.power=button(top,'Start camera',self.toggle)
        self.power.pack(side='right')
        self.index=ttk.Combobox(top,values=list(range(6)),width=3,state='readonly')
        self.index.current(0)
        self.index.pack(side='right',padx=10)
        label(top,'Camera',10,muted).pack(side='right')
        self.help=label(row(),'',10,muted,wraplength=620,justify='left')
        self.help.pack(fill='x')
        self.view=tk.Label(main,bg='#05090f',fg=muted,font=('Segoe UI',14),width=1,height=1)
        self.view.pack(fill='both',expand=True,pady=8)
        info=row()
        self.resetbtn=button(info,'Reset',self.reset)
        self.resetbtn.pack(side='right')
        self.readout=label(info,'',12,accent,wraplength=500,justify='left')
        self.readout.pack(side='left')
        self.extra=row()
        self.armbtn=button(self.extra,'Enable desktop control',self.arm)
        self.copy=button(self.extra,'Copy result',self.clip)
        def check(parent,name,var,fn=None):
            return tk.Checkbutton(parent,text=name,variable=var,command=fn,bg=bg,fg=fg,activebackground=bg,activeforeground=accent,selectcolor=panel,font=('Segoe UI',10))
        self.motion=check(self.extra,'Save motion photos',self.auto)
        self.slider=tk.Scale(self.extra,from_=1,to=30,variable=self.level,orient='horizontal',bg=bg,fg=fg,troughcolor=panel,highlightthickness=0,length=180,label='Change threshold %')
        tools=row()
        label(tools,'Zoom ',10,muted).pack(side='left')
        self.zoom=ttk.Combobox(tools,values=['1x','1.25x','1.5x','2x','3x'],state='readonly',width=6)
        self.zoom.current(0)
        self.zoom.pack(side='left')
        self.zoom.bind('<<ComboboxSelected>>',lambda e:self.reset())
        check(tools,'Timestamp',self.clock).pack(side='left',padx=6)
        self.cancel=button(tools,'Cancel timer',self.cancel_timer)
        self.cancel.pack(side='right')
        self.delay=ttk.Combobox(tools,values=['Instant','3 seconds','5 seconds','10 seconds','Burst x5'],state='readonly',width=12)
        self.delay.current(0)
        self.delay.pack(side='right',padx=5)
        label(tools,'Photo mode',10,muted).pack(side='right')
        bottom=row()
        self.filter=ttk.Combobox(bottom,values=['Natural','Mono','Warm','Edges','Blur faces','Document','Portrait','Low light','Sketch'],state='readonly',width=12)
        self.filter.current(0)
        self.filter.pack(side='left')
        self.flip=check(bottom,'Mirror',self.mirror,self.reset)
        self.flip.pack(side='left',padx=6)
        check(bottom,'Landmarks',self.overlay).pack(side='left')
        self.rec=button(bottom,'Record',self.record)
        self.rec.pack(side='right')
        button(bottom,'Photo',self.shoot).pack(side='right',padx=8)
        self.notice=label(row(),'Ready',9,muted)
        self.notice.pack(fill='x')
        root.bind('<Escape>',lambda e:self.disarm())
        root.protocol('WM_DELETE_WINDOW',self.quit)
        self.build_tools(button,check,label)
        self.studio=Studio(self)
        self.select('Studio')
        self.tick()

    def select(self,name):
        self.mode=name
        self.reset()
        self.title.config(text=name)
        self.help.config(text=tips[name])
        for n,b in self.buttons.items():
            b.config(bg=accent if n==name else panel,fg=bg if n==name else muted)
        for widget in self.extra.winfo_children(): widget.pack_forget()
        self.flip.config(state='disabled' if name=='QR reader' else 'normal')
        if name=='Motion':
            self.motion.pack(side='left')
            self.slider.pack(side='left')
        if name=='Desktop':
            self.deskbar.pack(side='left')
            self.armbtn.pack(side='left')
            self.change_profile()
        if name=='Air canvas': self.paintbar.pack(fill='x')
        if name=='Hands': self.checkbar.pack(fill='x')
        if name=='Studio': self.adjustbar.pack(fill='x')
        if name=='QR reader': self.copy.pack(side='left')

    def cancel_timer(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer=None
            self.notice.config(text='Photo sequence cancelled')
    def shoot(self):
        self.cancel_timer()
        if self.photo is None: return self.save()
        setting=self.delay.get()
        def step(seconds,remaining):
            self.timer=None
            if seconds:
                self.notice.config(text=f'Photo in {seconds} seconds')
                self.timer=self.root.after(1000,step,seconds-1,remaining)
            else:
                self.save()
                if remaining>1: self.timer=self.root.after(450,step,0,remaining-1)
        step(int(setting.split()[0]) if 'seconds' in setting else 0,5 if setting=='Burst x5' else 1)
    def reset(self):
        self.cancel_timer()
        self.disarm()
        self.auto.set(False)
        self.engine.reset()
        self.art.end()
        self.checkup=None
        self.runcheck.config(text='Start 100 trials')
        self.target=Practice()
        self.lost=None
        self.until=0
        self.photo=None
        self.readout.config(text='Waiting for video')
        self.view.config(image='',text='Start camera to begin' if self.cap is None else 'Preparing…')
    def clip(self):
        if self.engine.qr:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.engine.qr)
            self.notice.config(text='QR text copied')
    def test_remote(self):
        if self.pending is not None:
            self.disarm()
            return
        profile=self.profile.get()
        if profile not in ('Slides','Media'): return
        if not win: return self.notice.config(text='Test requires Windows.')
        self.disarm()
        key=39 if profile=='Slides' else 179
        win.GetAsyncKeyState(27)
        def countdown(left):
            self.pending=None
            if win.GetAsyncKeyState(27)&0x8001:
                self.disarm()
                return
            if left:
                self.testkey.config(text=f'Cancel ({left}s)')
                self.notice.config(text='Alt+Tab to the slideshow now.' if key==39 else 'Testing Play/Pause. Make sure a player has media loaded.')
                self.pending=self.root.after(1000,countdown,left-1)
                return
            self.testkey.config(text='Test key in 5s')
            if key==39 and own_window(win):
                return self.notice.config(text='Test skipped. Switch to the slideshow during the countdown.')
            try:
                send_key(win,key)
                self.notice.config(text='Windows accepted the test key. Return here to enable gestures.')
            except OSError as err: self.notice.config(text=str(err))
        countdown(5)
    def disarm(self):
        if self.pending is not None:
            self.root.after_cancel(self.pending)
            self.pending=None
            self.testkey.config(text='Test key in 5s')
            self.notice.config(text='Key test cancelled.')
        self.remote=Remote()
        self.armed=False
        self.armbtn.config(text='Enable desktop control',bg='#213142')
    def arm(self):
        if self.armed: return self.disarm()
        if self.profile.get()=='Practice': return
        if not win or self.cap is None:
            return self.notice.config(text='Start a camera on Windows to enable controls.')
        if messagebox.askokcancel('Desktop control','Gestures will control your active Windows app. Press Esc to stop. Enable now?'):
            if self.cap is None or self.mode!='Desktop': return
            self.engine.reset()
            self.lost=None
            self.disarm()
            win.GetAsyncKeyState(27)
            self.last=time.monotonic()
            self.armed=True
            self.notice.config(text='Control enabled. For Slides switch to the presentation now. Esc stops controls.')
            self.armbtn.config(text='Stop control  /  Esc',bg='#a3384f')
    def toggle(self):
        if self.cap is not None: return self.stop()
        self.cap=cv.VideoCapture(int(self.index.get()))
        if not self.cap.isOpened():
            self.stop()
            return self.notice.config(text='Camera unavailable. Check permissions, close other camera apps or try another number.')
        self.cap.set(3,960)
        self.cap.set(4,540)
        self.last=time.monotonic()
        self.power.config(text='Stop camera')
        self.index.config(state='disabled')
        self.notice.config(text='Processing locally   /   Video has no audio')
    def stop(self):
        self.finish()
        if self.cap is not None: self.cap.release()
        self.cap=None
        self.reset()
        self.power.config(text='Start camera')
        self.index.config(state='readonly')
        self.status.config(text='Camera off')
    def quit(self):
        self.studio.stop()
        self.stop()
        self.engine.close()
        self.root.destroy()
    def folder(self):
        try:
            out.mkdir(parents=True,exist_ok=True)
            if win: os.startfile(str(out))
            else: self.notice.config(text=str(out))
        except OSError as exc: self.notice.config(text=str(exc))
    def path(self,ext):
        out.mkdir(parents=True,exist_ok=True)
        return out/(self.mode+'-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+ext)
    def save(self):
        if self.photo is None: return self.notice.config(text='Start camera first.')
        try:
            p=self.path('.jpg')
            ok,data=cv.imencode('.jpg',self.photo)
            if not ok: raise OSError('Image encoding failed')
            p.write_bytes(data.tobytes())
            self.notice.config(text='Saved  /  '+p.name)
        except (OSError,cv.error) as exc:
            self.auto.set(False)
            self.notice.config(text=str(exc))
    def finish(self):
        if self.writer is not None:
            self.writer.release()
            self.writer=None
            self.rec.config(text='Record',bg='#213142')
            self.notice.config(text='Recording ended  /  '+self.video.name)
    def record(self):
        if self.writer is not None: return self.finish()
        if self.photo is None: return self.notice.config(text='Start camera first.')
        try:
            self.video=self.path('.avi')
            self.writer=cv.VideoWriter(str(self.video),cv.VideoWriter_fourcc(*'MJPG'),20,self.photo.shape[1::-1])
            if not self.writer.isOpened(): raise OSError('Video writer unavailable')
            self.next_frame=time.monotonic()
            self.rec.config(text='Stop recording',bg='#a3384f')
        except (OSError,cv.error) as exc:
            self.finish()
            self.notice.config(text=str(exc))
    def tick(self):
        try:
            if self.cap is not None: self.frame()
        except Exception as exc:
            traceback.print_exc()
            self.stop()
            self.notice.config(text=str(exc)[:100])
        self.root.after(12 if self.cap is not None else 100,self.tick)
    def frame(self):
        ok,f=self.cap.read()
        if not ok: raise RuntimeError('Camera disconnected. Try starting again.')
        if self.mirror.get() and self.mode!='QR reader': f=cv.flip(f,1)
        f=crop_zoom(f,float(self.zoom.get()[:-1]))
        self.engine.pointer.speed=self.speed.get()
        text,e=self.engine.process(f,self.mode,self.overlay.get(),self.level.get())
        t=time.monotonic()
        f=document(f) if self.filter.get()=='Document' else effect(f,self.filter.get())
        self.photo,text=self.compose(f,text,e,t,win)
        if self.clock.get():
            date=datetime.now().strftime('%Y-%m-%d  %H:%M:%S')
            for color,thick in [((0,0,0),4),((255,255,255),1)]:
                cv.putText(self.photo,date,(16,f.shape[0]-16),cv.FONT_HERSHEY_SIMPLEX,.6,color,thick,cv.LINE_AA)
        if e==('motion',) and self.auto.get() and t-self.snap>=3:
            self.snap=t
            self.save()
        if self.writer is not None:
            self.next_frame=max(t-1,self.next_frame)
            while self.next_frame<=t:
                self.writer.write(self.photo)
                self.next_frame+=.05
        self.fps=.85*self.fps+.15/max(.001,t-self.last)
        self.last=t
        self.status.config(text=f'LIVE    {self.fps:.0f} fps'+('    REC' if self.writer is not None else ''))
        self.readout.config(text=('CONTROL ON   /   ' if self.armed else '')+(' '.join(text.split())[:82]))
        display=guides(self.photo,self.grid.get(),self.peaking.get()) if self.mode=='Studio' else self.photo
        img=Image.fromarray(cv.cvtColor(display,cv.COLOR_BGR2RGB))
        ratio=min(self.view.winfo_width()/img.width,self.view.winfo_height()/img.height)
        img=img.resize((max(1,int(img.width*ratio)),max(1,int(img.height*ratio))))
        self.preview=ImageTk.PhotoImage(img)
        self.view.config(image=self.preview,text='')

if __name__=='__main__':
    root=tk.Tk()
    App(root)
    root.mainloop()
