import unittest,tempfile
from pathlib import Path
from unittest.mock import Mock
import numpy as np
import app
from vision import Tracking,cv,effect,angle,classify

class CameraTests(unittest.TestCase):
    def test_modes(self):
        v=Tracking()
        self.addCleanup(v.close)
        frame=np.zeros((360,640,3),np.uint8)
        for mode in app.tips:
            v.reset()
            self.assertIsNone(v.process(frame.copy(),mode)[1])
        for name in ['Warm','Mono','Edges','Blur faces']:
            self.assertEqual(effect(frame.copy(),name).shape,frame.shape)
        v.reset()
        v.process(frame,'Motion')
        self.assertEqual(v.process(255-frame,'Motion')[1],('motion',))
        qr=cv.QRCodeEncoder_create().encode('local camera test')
        qr=cv.resize(qr,None,fx=9,fy=9,interpolation=cv.INTER_NEAREST)
        self.assertEqual(v.process(cv.cvtColor(qr,cv.COLOR_GRAY2BGR),'QR reader')[0],'local camera test')

    def test_gestures(self):
        v=Tracking()
        p=[(0,0)]*21
        p[9]=(0,100)
        p[8]=(0,170)
        self.assertEqual(classify(p),'Point')
        p[4]=(1,169)
        self.assertEqual(classify(p),'Pinch')
        self.assertIsNone(v.action('Pinch',.3,.5,1))
        self.assertIsNone(v.action('Point',.3,.5,1.8))
        self.assertEqual(v.action('Point',.3,.5,2)[0],'move')
        self.assertIsNone(v.action('Pinch',.3,.5,3))
        self.assertEqual(v.action('Pinch',.3,.5,3.2),('click',))
        self.assertIsNone(v.action('Pinch',.3,.5,4))
        v.action('Palm',.2,.4,5)
        self.assertEqual(v.action('Palm',.6,.4,5.4),('key',39))
        v.action('Two fingers',.2,.2,6)
        self.assertEqual(v.action('Two fingers',.2,.4,6.1),('scroll',-1))
        v.action('Fist',.2,.4,7)
        self.assertEqual(v.action('Fist',.2,.4,7.4),('stop',))
        self.assertEqual(angle((1,0),(0,0),(0,1)),90)

    def test_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            old=app.out
            app.out=Path(tmp)
            self.addCleanup(setattr,app,'out',old)
            a=app.App.__new__(app.App)
            a.mode='Studio'
            a.photo=np.full((360,640,3),125,np.uint8)
            a.notice=a.rec=Mock()
            a.writer=None
            a.save()
            self.assertEqual(cv.imread(str(next(app.out.glob('*.jpg')))).shape,a.photo.shape)
            a.record()
            for _ in range(10): a.writer.write(a.photo)
            a.finish()
            reader=cv.VideoCapture(str(a.video))
            self.assertTrue(reader.read()[0])
            reader.release()

if __name__=='__main__': unittest.main()
