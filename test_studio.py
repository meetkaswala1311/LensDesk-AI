import unittest
from unittest.mock import Mock
from types import SimpleNamespace
import numpy as np
from speech import command,subtitles,chunks,Speech
from studio import Studio
from vision import crop_zoom,document
from app import App

class Extras(unittest.TestCase):
    def test_timing(self):
        rows=[(59.9999,61.2,'ગુજરાતી'),(3600,3601,'हिन्दी')]
        output=subtitles(rows)
        self.assertIn('00:01:00,000 --> 00:01:01,200',output)
        self.assertIn('01:00:00,000',output)
        self.assertIn('ગુજરાતી',output)
        self.assertIn('हिन्दी',output)

    def test_pause_and_flush(self):
        z=np.zeros(1600,np.float32)
        x=z+.05
        self.assertFalse(list(chunks([z]*90,16000)))
        parts=list(chunks([z]*10+[x]*12+[z]*10+[x]*4,16000))
        self.assertEqual(len(parts),2)
        self.assertAlmostEqual(parts[0][0],.7)
        self.assertAlmostEqual(parts[1][0],2.9)

    def test_commands(self):
        self.assertEqual(command('Take photo!'),'take photo')
        self.assertIsNone(command('please do not take photo'))
        w=Studio.__new__(Studio)
        w.rows=[]
        w.box=w.stats=w.commands=Mock()
        w.app=Mock()
        w.engine=Speech()
        w.line(0,1,'Take photo.',False)
        w.app.save.assert_not_called()
        w.line(1,2,'Take photo.',True)
        w.app.save.assert_called_once()
        w.engine.stop.set()
        w.line(2,3,'Take photo.',True)
        w.app.save.assert_called_once()

    def test_file_worker(self):
        task=Speech()
        model=Mock()
        model.transcribe.return_value=([SimpleNamespace(start=.2,end=1.2,text=' hello ')],None)
        task.model=('tiny',model)
        task.run('test.mp4','Hindi',True,'tiny')
        self.assertIn(('line',.2,1.2,'hello',False),list(task.events.queue))
        self.assertEqual(model.transcribe.call_args.kwargs['task'],'translate')
        self.assertEqual(model.transcribe.call_args.kwargs['language'],'hi')

    def test_effects(self):
        f=np.zeros((360,640,3),np.uint8)
        f[90:270,160:480]=255
        self.assertTrue((crop_zoom(f,2)==255).all())
        self.assertEqual(document(f).shape,f.shape)

    def test_burst(self):
        a=App.__new__(App)
        a.timer=None
        a.root=Mock()
        a.photo=True
        a.root.after.side_effect=lambda delay,fn,*args:fn(*args)
        a.save=Mock()
        a.delay=Mock()
        a.delay.get.return_value='Burst x5'
        a.shoot()
        self.assertEqual(a.save.call_count,5)
