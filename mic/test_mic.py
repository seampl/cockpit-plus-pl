import json, socket, struct, tempfile, threading, base64, unittest
from pathlib import Path
from unittest.mock import patch
from tool import mic

class FakePCM:
    closed = False
    def snd_pcm_readi(self, handle, buf, frames):
        buf.raw = struct.pack('<8h', 4096, -8192, *([31000]*6))*frames
        return frames
    def snd_pcm_close(self, handle):
        self.closed = True

class TestMic(unittest.TestCase):
    def test_select(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ('smartx_SpeechSink_CF_2MIC_6REF_c','random','smartx_VoiceNotesSink_CF_24_MONO_c'):
                Path(d,name).touch()
            self.assertEqual(mic.scan(d),['26','VN'])

    def test_mono(self):
        db,tracks=mic.levels(struct.pack('<2h',0,30000)*50,2,1)
        self.assertEqual(db,[-96])
        self.assertEqual(len(tracks[0]),50)

    def test_stream(self):
        driver=FakePCM()
        with patch.object(mic,'open_pcm',return_value=(driver,1)):
            a,b=socket.socketpair()
            with a,b,b.makefile('rb') as client:
                t=threading.Thread(target=mic.capture,args=(a,'26'),daemon=True)
                b.settimeout(4)
                t.start()
                frames=[json.loads(client.readline()) for i in range(30)]
                self.assertEqual(json.loads(client.readline()),{'done':True})
                t.join(1)
                self.assertEqual(frames[0]['db'],[-18,-12])
                self.assertEqual(b''.join(base64.b64decode(m['pcm']) for m in frames),struct.pack('<2h',4096,-8192)*72000)
                self.assertTrue(driver.closed)

    def test_cancel(self):
        driver=FakePCM()
        a,b=socket.socketpair()
        with a,patch.object(mic,'open_pcm',return_value=(driver,1)):
            b.close()
            mic.capture(a,'26')
            self.assertTrue(driver.closed)

    def test_untrusted(self):
        a,b=socket.socketpair()
        with a,b,patch.object(mic,'registry_uid',return_value=None),patch.object(mic,'capture') as cap:
            b.sendall(b'26\n')
            mic.serve(a)
            cap.assert_not_called()

    def test_alsa(self):
        lib,pcm=mic.open_pcm('null',2)
        self.assertEqual(lib.snd_pcm_close(pcm),0)

if __name__ == '__main__':
    unittest.main()
