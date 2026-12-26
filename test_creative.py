import unittest
from unittest.mock import Mock
import numpy as np
import cv2 as cv
from creative import Drawing,Practice,adjust,guides,look,mapped
from controls import route,dispatch,Pointer,GestureCheck
from vision import Tracking
from workspace import Workspace

class ArtTests(unittest.TestCase):
    def setUp(self):
        self.d=Drawing()
        self.f=np.zeros((150,240,3),np.uint8)
        self.d.size(self.f)
    def test_shapes(self):
        for name in ['Pen','Line','Rectangle','Ellipse']:
            with self.subTest(name):
                d=self.d
                d.stroke((25,25),name,'Black',4)
                d.stroke((80,80),name,'Black',4)
                d.stroke((150,100),name,'Black',4)
                d.end()
                self.assertTrue(d.layer[:,:,3].any())
                if name in ('Line','Rectangle','Ellipse'): self.assertEqual(d.layer[80,80,3],0)
                d.edit('Clear')
                self.assertFalse(d.layer.any())
    def test_undo_eraser(self):
        d=self.d
        d.stroke((40,40),'Pen','Sky',4)
        d.end()
        d.stroke((40,40),'Eraser','Sky',6)
        d.edit('Undo')
        self.assertEqual(d.layer[40,40,3],255)
        d.edit('Redo')
        self.assertFalse(d.layer.any())
        d.edit('Undo')
        d.edit('Clear')
        d.edit('Undo')
        self.assertTrue(d.layer.any())
    def test_air(self):
        d=self.d
        for x in (10,11,20,30,200,201):
            d.air((x,50),'Pen','Gold',4)
        self.assertEqual(d.layer[50,100,3],0)
        self.assertEqual(d.layer[50,11,3],255)
        d.air(None,'Pen','Gold',4)
        self.assertFalse(d.active)
        d.stroke((5,5),'Pen','Mint',3,True)
        d.air(None,'Pen','Gold',4)
        self.assertTrue(d.mouse)
    def test_background_and_export(self):
        self.d.stroke((30,30),'Pen','Coral',5)
        for back,value in [('Paper',248),('Slate',39),('Camera',0)]:
            out=self.d.render(self.f.copy(),back)
            self.assertEqual(out[0,0,0],value)
            self.assertEqual(out[30,30,0],103)
        self.assertTrue(np.array_equal(cv.imdecode(cv.imencode('.png',self.d.layer)[1],-1),self.d.layer))
    def test_guide_and_adjust(self):
        self.f[:,100:]=100
        orig=self.f.copy()
        self.assertTrue((guides(self.f,True,False)!=orig).any())
        self.assertTrue((guides(self.f,False,True)!=orig).any())
        self.assertTrue(np.array_equal(self.f,orig))
        self.assertEqual(adjust(self.f,20,100)[0,0,0],20)
        self.assertEqual(adjust(self.f,0,150)[0,-1,0],86)
    def test_camera_looks(self):
        engine=Tracking()
        self.addCleanup(engine.close)
        self.f[:,100:]=100
        for name in ('Low light','Sketch','Portrait'):
            img=look(self.f.copy(),name,engine.models)
            self.assertEqual(img.shape,self.f.shape)
            self.assertFalse(np.array_equal(img,self.f))

class InputTests(unittest.TestCase):
    def test_profiles(self):
        for e in [('move',.5,.5),('click',),('key',39),('scroll',1)]:
            self.assertIsNone(route('Practice',e,'Left'))
        self.assertIsNone(route('Pointer',('key',39),'Right'))
        self.assertIsNone(route('Slides',('click',),'Left'))
        self.assertEqual(route('Slides',('key',37),'Left'),('key',37))
        for e,v in [(('click',),179),(('scroll',-1),174),(('scroll',1),175),(('key',37),177),(('key',39),176)]:
            self.assertEqual(route('Media',e,'Double'),('key',v))
    def test_os_events(self):
        w=Mock()
        w.GetSystemMetrics.return_value=1001
        dispatch(w,('move',.5,.5))
        w.SetCursorPos.assert_called_once_with(500,500)
        for button,flags in [('Right',[8,16]),('Left',[2,4]),('Double',[2,4,2,4])]:
            w.reset_mock()
            dispatch(w,route('Pointer',('click',),button))
            self.assertEqual([c.args[0] for c in w.mouse_event.call_args_list],flags)
        w.MapVirtualKeyW.return_value=75
        w.SendInput.return_value=2
        dispatch(w,('key',37))
        self.assertEqual(w.SendInput.call_count,1)
        dispatch(w,('scroll',-1))
        w.mouse_event.assert_called_with(2048,0,0,-120,0)
    def test_jitter(self):
        p=Pointer()
        for speed in ('Fast','Steady','Balanced'):
            p.clear()
            p.speed=speed
            self.assertIsNone(p.update('Point',.5,.5,0))
            self.assertEqual(p.update('Point',.501,.501,.12),('move',.5,.5))
            self.assertIsNone(p.update('Pinch',.3,.3,.15))
            self.assertIsNone(p.update('Pinch',.3,.3,.2))
            self.assertEqual(p.update('Pinch',.3,.3,.31),('click',))
            self.assertIsNone(p.update('Pinch',.3,.3,1))
            p.clear()
            self.assertIsNone(p.update('Pinch',.3,.3,2))
    def test_lost(self):
        w=Workspace()
        w.engine=Tracking()
        w.mode='Desktop'
        w.filter=w.profile=Mock()
        w.profile.get.return_value='Pointer'
        w.clicktype=Mock()
        w.armed=True
        w.last=2.5
        w.lost=0
        w.until=0
        w.notice=Mock()
        w.disarm=Mock(side_effect=lambda:setattr(w,'armed',False))
        win=Mock()
        w.compose(None,'No hand',None,2.6,win)
        w.disarm.assert_called_once()
        self.assertFalse(win.mock_calls)
    def test_practice(self):
        p=Practice()
        f=np.zeros((360,640,3),np.uint8)
        p.paint(f,('move',.5,.5))
        p.paint(f,('click',))
        self.assertIn('50.0%',p.paint(f,('click',)))
    def test_check(self):
        check=GestureCheck()
        for i,label in enumerate(check.items):
            for t in (0,1.65,1.8,2.2,2.45):
                check.update(label if i%4 else 'No hand',3*i+t)
        self.assertTrue(check.paused)
        self.assertEqual(len(check.results),100)
        self.assertEqual(sum(x for _,x in check.results),75)
        self.assertIn('15/20',check.detail())
