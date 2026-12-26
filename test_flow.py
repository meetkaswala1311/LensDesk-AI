"""Exercise App mode transitions using a simulated camera and widget stand-ins."""
from unittest import TestCase
from unittest.mock import patch,MagicMock
from contextlib import ExitStack
import time
from types import SimpleNamespace
import numpy as np
import app

def widget(*args,**kwargs):
    m=MagicMock()
    m.get.return_value=kwargs.get('value')
    if 'values' in kwargs:
        m.get.return_value=kwargs['values'][0]
    m.set.side_effect=lambda v:setattr(m.get,'return_value',v)
    m.winfo_width.return_value=640
    m.winfo_height.return_value=360
    m.width.return_value=640
    m.height.return_value=360
    return m

class SimulatedFlow(TestCase):
    def test_pipeline(self):
        with ExitStack() as stack:
            for w in ('Frame','Label','Button','Checkbutton','Scale','BooleanVar','IntVar','Toplevel'):
                stack.enter_context(patch.object(app.tk,w,widget))
            for module,name in [(app.ttk,'Combobox'),(app.ImageTk,'PhotoImage')]:
                stack.enter_context(patch.object(module,name,widget))
            stack.enter_context(patch('studio.ScrolledText',widget))
            obj=app.App(widget())
            self.addCleanup(obj.quit)
            obj.cap=MagicMock()
            obj.cap.read.side_effect=lambda:(True,np.zeros((360,640,3),np.uint8))
            obj.last=time.monotonic()
            for mode in app.tips:
                obj.select(mode)
                obj.frame()
                self.assertFalse(obj.armed)
                self.assertEqual(obj.photo.shape,(360,640,3))
            obj.select('Air canvas')
            obj.frame()
            obj.pen(SimpleNamespace(x=80,y=50),True)
            obj.pen(SimpleNamespace(x=220,y=120),False)
            obj.art.end()
            obj.frame()
            self.assertTrue(obj.photo.any())
            obj.select('Desktop')
            for mode in ['Practice','Pointer','Slides','Media']:
                obj.profile.set(mode)
                obj.change_profile()
                obj.frame()
                self.assertFalse(obj.armed)
            obj.select('Hands')
            obj.start_check()
            obj.frame()
            self.assertIsNotNone(obj.checkup.started)
