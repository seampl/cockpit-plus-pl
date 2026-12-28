"""Finite, local-only microphone tests for BMW Mic Explorer."""
import array
import base64
import ctypes as C
import json
import math
import os
import select
import signal
import socket
import stat
import struct
import time

RATE = 24000
SECONDS = 3
SOCK = '/run/seampl-mic/control'
PROFILES = {
    '26': ('SpeechSink_CF_2MIC_6REF', 8, 2),
    '21': ('SpeechSink_CF_2MIC_1REF_SPEECH', 3, 2),
    '16': ('SpeechSink_CF_1MIC_6REF', 7, 1),
    '11': ('SpeechSink_CF_1MIC_1REF_SPEECH', 2, 1),
    'VN': ('VoiceNotesSink_CF_24_MONO', 1, 1),
}


def registry_uid(root='/var/opt/public/oap'):
    fd = os.open(root, os.O_DIRECTORY | os.O_RDONLY)
    try:
        for name in ('oap_12201', 'data', 'apps', 'seampl_mic.json'):
            nxt = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
            os.close(fd)
            fd = nxt
            info = os.fstat(fd)
            if info.st_uid not in (0, 12201) or info.st_mode & 2:
                return None
        if not stat.S_ISREG(info.st_mode) or info.st_size > 1048576:
            return None
        uid = str(json.loads(os.read(fd, 1048576))['userId'])
        return int(uid) if uid.isdecimal() and 0 < int(uid) < 2**32-1 else None
    finally:
        os.close(fd)


def scan(folder='/run/smartx'):
    names = set(os.listdir(folder))
    return [k for k, (name, _, _) in PROFILES.items() if 'smartx_' + name + '_c' in names]


def levels(raw, channels, count):
    values = array.array('h', raw)
    tracks = [values[i::channels] for i in range(count)]
    def db(track):
        rms = math.sqrt(sum(x*x for x in track)/len(track))
        return max(-96, round(20*math.log10(max(0.5, rms)/32768)))
    return [db(track) for track in tracks], tracks


def open_pcm(name, channels):
    lib = C.CDLL('libasound.so.2')
    ptr = C.c_void_p
    lib.snd_pcm_open.argtypes = [C.POINTER(ptr), C.c_char_p, C.c_int, C.c_int]
    lib.snd_pcm_set_params.argtypes = [ptr, C.c_int, C.c_int, C.c_uint, C.c_uint, C.c_int, C.c_uint]
    lib.snd_pcm_readi.argtypes = [ptr, ptr, C.c_ulong]
    lib.snd_pcm_readi.restype = C.c_long
    for func in (lib.snd_pcm_prepare, lib.snd_pcm_start, lib.snd_pcm_close):
        func.argtypes = [ptr]
    handle = ptr()
    def check(stage, result):
        if result < 0:
            raise RuntimeError(stage + str(result))
    check('open', lib.snd_pcm_open(C.byref(handle), name.encode(), 1, 1))
    try:
        check('params', lib.snd_pcm_set_params(handle, 2, 3, channels, RATE, 1, 100000))
        check('prepare', lib.snd_pcm_prepare(handle))
        check('start', lib.snd_pcm_start(handle))
    except BaseException:
        lib.snd_pcm_close(handle)
        raise
    return lib, handle


def send(conn, **data):
    conn.sendall(json.dumps(data, separators=(',', ':')).encode()+b'\n')


def capture(conn, key):
    name, channels, count = PROFILES[key]
    deadline = time.monotonic()+5
    lib, pcm = open_pcm('smartx:'+name, channels)
    try:
        frames = RATE//10
        buf = C.create_string_buffer(2*frames*channels)
        left = RATE*SECONDS
        raw = bytearray()
        while left:
            if select.select([conn], [], [], 0)[0]:
                return
            if time.monotonic() > deadline:
                raise RuntimeError('timeout')
            n = lib.snd_pcm_readi(pcm, buf, min(left, frames))
            if n in (-11, 0):
                time.sleep(.008)
                continue
            if n < 0:
                raise RuntimeError('read'+str(n))
            raw.extend(buf.raw[:2*n*channels])
            left -= n
            if len(raw) >= 2*frames*channels or not left:
                db, tracks = levels(raw, channels, count)
                send(conn, db=db, pcm=base64.b64encode(raw if count == channels else
                     (tracks[0].tobytes() if count == 1 else interleave(tracks))).decode())
                raw.clear()
    finally:
        lib.snd_pcm_close(pcm)
    send(conn, done=True)


def interleave(tracks):
    result = array.array('h', [0]) * (2*len(tracks[0]))
    result[::2], result[1::2] = tracks
    return result.tobytes()


def serve(conn):
    uid = struct.unpack('3i', conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]
    if uid != registry_uid():
        return
    conn.settimeout(1)
    with conn.makefile('rb') as stream:
        cmd = stream.readline(32).decode('ascii').strip()
        profiles = scan()
        if cmd == 'scan':
            send(conn, profiles=profiles)
        elif cmd in profiles:
            capture(conn, cmd)
        else:
            send(conn, error='profile')


def main():
    os.umask(0o077)
    if os.path.exists(SOCK):
        os.unlink(SOCK)
    with socket.socket(socket.AF_UNIX) as server:
        server.bind(SOCK)
        os.chown(SOCK, 0, 12202)
        os.chmod(SOCK, 0o660)
        server.listen(2)
        while True:
            conn, _ = server.accept()
            with conn:
                signal.alarm(8)
                try:
                    serve(conn)
                except Exception as exc:
                    code = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
                    try:
                        send(conn, error=code)
                    except OSError:
                        pass
                finally:
                    signal.alarm(0)


if __name__ == '__main__':
    main()
