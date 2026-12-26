"""Local speech recognition. Workers only communicate with Tk via queues."""
import importlib.util
import importlib,queue,re,subprocess,sys,threading,time
from pathlib import Path
import numpy as np

LANG={'Auto':None,'English':'en','Hindi':'hi','Gujarati':'gu','Spanish':'es','French':'fr','German':'de'}
COMMANDS={'take photo','start recording','stop recording','stop camera'}

def command(text):
    s=re.sub('[^a-z ]','',text.lower()).strip()
    return s if s in COMMANDS else None

def stamp(seconds):
    h,rem=divmod(round(seconds*1000),3600000)
    m,rem=divmod(rem,60000)
    s,ms=divmod(rem,1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'

def subtitles(rows):
    return ''.join(f'{i}\n{stamp(a)} --> {stamp(max(a+.05,b))}\n{txt}\n\n'
                   for i,(a,b,txt) in enumerate(rows,1))

def chunks(blocks,rate):
    # Split at a pause or after 8 seconds. Keep a short lead-in.
    buffer=[]
    active=False
    quiet=pos=0
    for data in blocks:
        loud=np.sqrt(np.mean(data*data))>.006
        active=active or loud
        quiet=0 if loud else quiet+len(data)
        buffer.append(data)
        pos+=len(data)
        if not active:
            buffer=buffer[-3:]
        elif quiet>=rate*.65 or len(buffer)>=80:
            audio=np.concatenate(buffer)
            yield (pos-len(audio))/rate,audio
            buffer=[]
            active=False
            quiet=0
    if active:
        audio=np.concatenate(buffer)
        yield (pos-len(audio))/rate,audio

class Speech:
    def __init__(self):
        self.events=queue.Queue()
        self.stop=threading.Event()
        self.model=None
        self.busy=False

    def emit(self,*msg):
        self.events.put(msg)

    def start(self,source,language,translate,model):
        if self.busy: return
        self.busy=True
        self.stop.clear()
        threading.Thread(target=self.run,args=(source,language,translate,model),daemon=True).start()

    def load(self,name):
        if self.model and self.model[0]==name: return self.model[1]
        if importlib.util.find_spec('faster_whisper') is None:
            self.emit('status','Installing speech packages… See the terminal for progress.')
            subprocess.run([sys.executable,'-m','pip','install','-r',str(Path(__file__).with_name('speech-requirements.txt'))],check=True)
            importlib.invalidate_caches()
        if self.stop.is_set(): return
        from faster_whisper import WhisperModel
        self.emit('status','Loading Whisper '+name+'… First use downloads the model.')
        try: engine=WhisperModel(name,device='cpu',compute_type='int8',local_files_only=True)
        except (OSError,ValueError,RuntimeError):
            engine=WhisperModel(name,device='cpu',compute_type='int8')
        self.model=(name,engine)
        return engine

    def run(self,source,language,translate,name):
        try:
            engine=self.load(name)
            if self.stop.is_set(): return
            def decode(data,offset,live):
                parts,_=engine.transcribe(data,language=LANG[language],task='translate' if translate else 'transcribe',
                     beam_size=1,vad_filter=True,condition_on_previous_text=False,
                     vad_parameters={'min_silence_duration_ms':450})
                for part in parts:
                    if self.stop.is_set() and not live: break
                    text=part.text.strip()
                    if text: self.emit('line',offset+part.start,offset+part.end,text,live)
            if source:
                self.emit('status','Transcribing '+Path(source).name)
                decode(source,0,False)
            else:
                import sounddevice as sd
                rate=int(sd.query_devices(kind='input')['default_samplerate'])
                pending=queue.Queue(maxsize=300)
                overflow=threading.Event()
                def capture(data,frames,clock,status):
                    if self.stop.is_set(): raise sd.CallbackStop
                    if status: overflow.set()
                    try: pending.put_nowait(data[:,0].copy())
                    except queue.Full: overflow.set()
                def blocks():
                    while not self.stop.is_set():
                        if overflow.is_set(): raise RuntimeError('Microphone overflow. Try Tiny or transcribe a file.')
                        try: yield pending.get(timeout=.2)
                        except queue.Empty: pass
                with sd.InputStream(samplerate=rate,channels=1,dtype='float32',blocksize=rate//10,callback=capture):
                    self.emit('status','Listening • Pause briefly between phrases.')
                    for t,audio in chunks(blocks(),rate):
                        if rate!=16000:
                            from scipy.signal import resample_poly
                            audio=resample_poly(audio,16000,rate).astype('float32')
                        decode(audio,t,True)
                        if self.stop.is_set(): break
        except Exception as exc:
            self.emit('error',str(exc))
        finally:
            self.emit('done')
