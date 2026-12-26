import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText
from pathlib import Path
from speech import Speech,LANG,command,subtitles,stamp
from queue import Empty

class Studio:
    def __init__(self,app):
        self.app=app
        self.engine=Speech()
        self.rows=[]
        self.failed=False
        w=self.w=tk.Toplevel(app.root)
        w.withdraw()
        w.title('LensDesk   /   Speech studio')
        w.geometry('680x590')
        w.minsize(630,530)
        w.config(bg='#101923',padx=18,pady=14)
        w.protocol('WM_DELETE_WINDOW',self.hide)
        def row():
            frame=tk.Frame(w,bg='#101923')
            frame.pack(fill='x',pady=5)
            return frame
        def label(r,t,color='#a5b9ca',size=10):
            obj=tk.Label(r,text=t,fg=color,bg='#101923',font=('Segoe UI',size),wraplength=585,justify='left')
            obj.pack(side='left')
            return obj
        def btn(r,t,fn):
            b=tk.Button(r,text=t,command=fn,fg='white',bg='#24394c',relief='flat',padx=10,pady=6,font=('Segoe UI',10,'bold'))
            b.pack(side='left',padx=(0,7))
            return b
        label(row(),'Speech studio','#62ebc2',18)
        label(row(),'First use installs speech packages and downloads a model. Audio stays on this computer. Each new session starts a new transcript.')
        r=row()
        self.options=[]
        for title,values,width in [('Language ',list(LANG),11),('  Model ',['Tiny','Base','Small'],8),('  Output ',['Original','English translation'],18)]:
            label(r,title)
            box=ttk.Combobox(r,values=values,width=width,state='readonly')
            box.current(0)
            box.pack(side='left')
            self.options.append(box)
        self.commands=tk.BooleanVar()
        self.check=tk.Checkbutton(row(),text='Enable live English camera commands for this session',variable=self.commands,
             bg='#101923',fg='white',selectcolor='#24394c',activebackground='#101923',activeforeground='white')
        self.check.pack(side='left')
        label(row(),'Say “take photo”, “start recording”, “stop recording” or “stop camera”.')
        r=row()
        self.mic=btn(r,'Start microphone',lambda:self.begin(None))
        self.file=btn(r,'Import media',self.choose)
        self.stopbtn=btn(r,'Stop',self.stop)
        self.stopbtn.config(state='disabled')
        self.status=label(row(),'Ready','#62ebc2')
        self.box=ScrolledText(w,font=('Segoe UI',12),height=8,bg='#080e15',fg='white',relief='flat',wrap='word',padx=12,pady=10,state='disabled')
        self.box.pack(fill='both',expand=True,pady=6)
        r=row()
        btn(r,'Copy text',self.copy)
        btn(r,'Save TXT',lambda:self.export('.txt'))
        btn(r,'Save SRT',lambda:self.export('.srt'))
        btn(r,'Clear',self.clear)
        self.stats=label(r,'0 words')
        self.poll()
    def show(self):
        self.w.deiconify()
        self.w.lift()
    def hide(self):
        self.stop()
        self.w.withdraw()
    def stop(self):
        self.commands.set(False)
        if self.engine.busy:
            self.engine.stop.set()
            self.status.config(text='Stopping after the current operation…')
    def choose(self):
        path=filedialog.askopenfilename(parent=self.w,filetypes=[('Audio or video','*.wav *.mp3 *.mp4 *.avi *.m4a *.ogg *.webm *.flac *.mkv'),('All files','*.*')])
        if path: self.begin(path)
    def clear(self):
        if self.engine.busy: return False
        if self.rows and not messagebox.askyesno('Clear transcript','Discard this transcript? Save it first if needed.',parent=self.w): return False
        self.rows=[]
        self.box.config(state='normal')
        self.box.delete('1.0','end')
        self.box.config(state='disabled')
        self.stats.config(text='0 words')
        return True
    def begin(self,path):
        lang,model,output=[o.get() for o in self.options]
        translate=output!='Original'
        if path or translate: self.commands.set(False)
        if not self.clear(): return
        self.failed=False
        self.status.config(text='Preparing…')
        for item in [self.mic,self.file,self.check,*self.options]: item.config(state='disabled')
        self.stopbtn.config(state='normal')
        self.app.disarm()
        self.app.voicebutton.config(text='Speech active')
        self.engine.start(path,lang,translate,model.lower())
    def text(self):
        return '\n'.join(t for _,_,t in self.rows)
    def copy(self):
        if self.rows:
            self.w.clipboard_clear()
            self.w.clipboard_append(self.text())
    def export(self,ext):
        if not self.rows: return
        target=filedialog.asksaveasfilename(parent=self.w,defaultextension=ext,initialfile='Transcript'+ext,filetypes=[(ext[1:].upper(),'*'+ext)])
        if target:
            try: Path(target).write_text(self.text() if ext=='.txt' else subtitles(self.rows),encoding='utf-8')
            except OSError as err: messagebox.showerror('Export',str(err),parent=self.w)
    def line(self,a,b,t,live):
        self.rows.append((a,b,t))
        self.box.config(state='normal')
        self.box.insert('end',stamp(a)[:8]+'    '+t+'\n')
        self.box.see('end')
        self.box.config(state='disabled')
        self.stats.config(text=f'{len(self.text().split())} words')
        if live and self.commands.get() and not self.engine.stop.is_set():
            app=self.app
            act=command(t)
            if app.cap is None or not act: return
            if act=='take photo': app.save()
            if act=='start recording' and app.writer is None: app.record()
            if act=='stop recording': app.finish()
            if act=='stop camera': app.stop()
    def poll(self):
        try:
            for _ in range(40):
                kind,*data=self.engine.events.get_nowait()
                if kind=='status': self.status.config(text=data[0])
                if kind=='line': self.line(*data)
                if kind=='error':
                    self.failed=True
                    self.status.config(text='Speech setup or input failed. Check internet, microphone and terminal.')
                    self.show()
                    messagebox.showerror('Speech studio',data[0][:600],parent=self.w)
                if kind=='done':
                    self.engine.busy=False
                    self.commands.set(False)
                    for o in self.options: o.config(state='readonly')
                    for widget in [self.mic,self.file,self.check]: widget.config(state='normal')
                    self.stopbtn.config(state='disabled')
                    self.app.voicebutton.config(text='Speech studio')
                    if not self.failed: self.status.config(text='Finished' if self.rows else 'No speech detected')
        except Empty: pass
        finally: self.w.after(100,self.poll)
