import unittest,ctypes
from unittest.mock import Mock,patch
from remote import Remote,Input,send_key
from controls import route
from app import App

class RemoteTests(unittest.TestCase):
    def test_held_commands(self):
        for profile,pose,key in [('Slides','Point',39),('Slides','Two fingers',37),('Media','Pinch',179)]:
            r=Remote()
            fired=[route(profile,r.update(profile,pose,(.4,.4),i/10),'Left') for i in range(30)]
            self.assertEqual(list(filter(None,fired)),[('key',key)])
    def test_swipe_after_pause(self):
        r=Remote()
        for i in range(35): self.assertIsNone(r.update('Slides','Palm',(.4,.4),i/10))
        self.assertEqual(r.update('Slides','Palm',(.6,.4),3.6),('key',39))
        for i in range(37,46): self.assertIsNone(r.update('Slides','Palm',(.4,.4),i/10))
        r.update('Slides','No hand',None,5)
        r.update('Slides','Palm',(.65,.4),5.1)
        self.assertEqual(r.update('Slides','Palm',(.4,.4),5.3),('key',37))
    def test_volume(self):
        r=Remote()
        r.update('Media','Two fingers',(.5,.5),0)
        self.assertEqual(r.update('Media','Two fingers',(.5,.35),.2),('scroll',1))
        self.assertEqual(r.update('Media','Two fingers',(.5,.5),.4),('scroll',-1))
    def test_win64_packets(self):
        self.assertEqual(ctypes.sizeof(Input),40)
        w=Mock()
        w.MapVirtualKeyW.return_value=77
        w.SendInput.return_value=2
        send_key(w,39)
        n,pair,size=w.SendInput.call_args.args
        self.assertEqual((n,size),(2,40))
        self.assertEqual([(p.kind,p.payload.keyboard.vk,p.payload.keyboard.flags) for p in pair],[(1,39,1),(1,39,3)])
        w.SendInput.return_value=0
        with self.assertRaises(OSError): send_key(w,179)
    def test_delay(self):
        a=App.__new__(App)
        a.pending=None
        a.profile=Mock()
        a.profile.get.return_value='Slides'
        a.root=a.notice=a.armbtn=a.testkey=Mock()
        with patch('app.win') as w,patch('app.own_window',return_value=False),patch('app.send_key') as send:
            w.GetAsyncKeyState.return_value=0
            a.test_remote()
            for i in range(5):
                send.assert_not_called()
                _,cb,left=a.root.after.call_args.args
                cb(left)
            send.assert_called_once_with(w,39)
            self.assertFalse(a.armed)
