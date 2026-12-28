"""Starts obeya in a real terminal with made-up logs, types into it and reads the screen back.
Windows uses a hidden console window, Linux and macOS use a pseudo terminal. Takes about 15 seconds."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

PROGRAM = pathlib.Path(__file__).resolve().parents[2] / 'skills' / 'implementaudit' / 'scripts' / 'obeya.py'
CODEX = '11111111-2222-3333-4444-555555555555'
CLAUDE = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
home = pathlib.Path(tempfile.mkdtemp())
stamp = lambda back: time.strftime('%Y-%m-%dT%H:%M:%S.000Z', time.gmtime(time.time() - back))
block = lambda *lines: '```ini\n' + '\n'.join(lines) + '\n```'
row = lambda **k: json.dumps(k, separators=(',', ':')) + '\n'


def codex(text, back):
    return row(timestamp=stamp(back), type='event_msg', payload=dict(type='item_completed', item=dict(type='AgentMessage', content=[dict(type='Text', text=text)])))


day = home / 'codex' / 'sessions' / '2030' / '01' / '01'
day.mkdir(parents=True)
(day / f'rollout-{CODEX}.jsonl').write_text(
    row(timestamp=stamp(60), type='event_msg', payload=dict(type='task_started'))
    + codex(block('PARENT_HOLON=Lead', 'CHILD_TASK=PARENT_ONE', 'STATUS=OPEN', 'PURPOSE=first job'), 50)
    + codex(block('PARENT_HOLON=PARENT_ONE', 'CHILD_TASK=CHILD_ONE', 'STATUS=OPEN'), 40)
    + codex(block('PARENT_HOLON=Lead', 'CHILD_TASK=BROKEN_ONE', 'STATUS=OPEN'), 30)
    + codex(block('CHILD_TASK=BROKEN_ONE', 'STATUS=RETURNED', 'RESULT=BLOCKED', 'ACCEPTED=NO', 'JOINED=NO'), 5), 'utf8')
project = home / 'claude' / 'projects' / 'made-up'
project.mkdir(parents=True)
(project / f'{CLAUDE}.jsonl').write_text(
    row(type='custom-title', customTitle='Made up session')
    + row(isSidechain=False, type='user', message=dict(role='user', content='go'), timestamp=stamp(20))
    + row(isSidechain=False, message=dict(type='message', role='assistant', content=[dict(type='text', text=block('PARENT_HOLON=Boss', 'CHILD_TASK=CLAUDE_JOB', 'STATUS=OPEN'))], stop_reason='tool_use'), type='assistant', timestamp=stamp(10)), 'utf8')
env = dict(os.environ, CODEX_HOME=str(home / 'codex'), CLAUDE_CONFIG_DIR=str(home / 'claude'), TERM='xterm-256color', LOCALAPPDATA=str(home / 'state'), XDG_STATE_HOME=str(home / 'state'))
recent = home / 'state' / 'obeya' / 'recent.json'
command = [sys.executable, '-I', '-X', 'utf8', str(PROGRAM)]


class Windows:
    def __init__(s):
        import ctypes as C
        import ctypes.wintypes as W
        s.C, s.W = C, W
        s.K = C.WinDLL('kernel32', use_last_error=True)
        s.K.CreateFileW.restype = W.HANDLE
        info = subprocess.STARTUPINFO()
        info.dwFlags, info.wShowWindow = 1, 0
        s.p = subprocess.Popen(command, creationflags=0x10, startupinfo=info, env=env)
        time.sleep(1.5)
        s.K.FreeConsole()
        assert s.K.AttachConsole(s.p.pid)

        class Key(C.Structure):
            _fields_ = [('down', W.BOOL), ('n', W.WORD), ('vk', W.WORD), ('scan', W.WORD), ('ch', C.c_wchar), ('state', W.DWORD)]

        class Record(C.Structure):
            _fields_ = [('type', W.WORD), ('key', Key)]
        s.Key, s.Record = Key, Record

    def open(s, name):
        return s.W.HANDLE(s.K.CreateFileW(name, 0xC0000000, 3, None, 3, 0, None))

    def send(s, records):
        h, n = s.open('CONIN$'), s.W.DWORD()
        assert s.K.WriteConsoleInputW(h, (s.Record * len(records))(*records), len(records), s.C.byref(n))
        s.K.CloseHandle(h)

    def type(s, text):
        s.send([s.Record(1, s.Key(1, 1, 0, 0, c, 0)) for c in text])

    def down(s, key=0x28, scan=0x50):
        s.send([s.Record(1, s.Key(d, 1, key, scan, '\0', 0x100)) for d in (1, 0)])

    def left(s):
        s.down(0x25, 0x4B)

    def look(s):
        h, n, wide = s.open('CONOUT$'), s.W.DWORD(), 120
        info = (s.C.c_short * 11)()
        s.K.GetConsoleScreenBufferInfo(h, s.C.byref(info))
        wide, top, bottom, out = info[0], info[6], info[8], []
        for y in range(top, bottom + 1):
            text = s.C.create_unicode_buffer(wide + 1)
            s.K.ReadConsoleOutputCharacterW(h, text, wide, s.W.DWORD(y << 16), s.C.byref(n))
            out.append(text.value.rstrip())
        s.K.CloseHandle(h)
        return '\n'.join(out)

    def end(s):
        return s.p.wait(5)


class Posix:
    def __init__(s):
        import fcntl
        import pty
        import struct
        import termios
        s.termios = termios
        s.master, s.slave = pty.openpty()
        fcntl.ioctl(s.slave, termios.TIOCSWINSZ, struct.pack('HHHH', 40, 110, 0, 0))
        s.before = termios.tcgetattr(s.slave)
        s.p = subprocess.Popen(command, stdin=s.slave, stdout=s.slave, stderr=s.slave, env=env, start_new_session=True)
        time.sleep(1.5)

    def type(s, text):
        os.write(s.master, text.encode())

    def down(s):
        s.type('\x1b[B')

    def left(s):
        s.type('\x1b[D')

    def look(s):
        """The last complete picture, without colours."""
        import re
        import select
        data = b''
        s.type('c')      # changes the picture, so it is drawn again
        end = time.time() + .6
        while time.time() < end:
            if select.select([s.master], [], [], .1)[0]:
                data += os.read(s.master, 65536)
        s.type('c')
        return re.sub(r'\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07]*\x07', '', data.decode('utf8', 'replace').split('\x1b[H')[-1])

    def end(s):
        code = s.p.wait(5)
        assert s.termios.tcgetattr(s.slave) == s.before, 'the terminal was not restored'
        return code


def tree():
    return {str(f.relative_to(PROGRAM.parent)): f.stat().st_mtime_ns for f in PROGRAM.parent.rglob('*') if f.is_file()}


before = tree()
run = lambda *a: subprocess.run(command + list(a), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=20)
picture = run(CODEX, '--once')
assert picture.returncode == 0 and b'PARENT_ONE' in picture.stdout and b'BROKEN_ONE' in picture.stdout and not recent.exists()
assert b'2 of 2 shown' in picture.stdout and b'EVERYTHING' not in picture.stdout and b'EVERYTHING 3' in run(CODEX, '--once', '--all').stdout
packaged = subprocess.run([sys.executable, '-I', '-S', '-B', str(PROGRAM), CODEX, '--once'], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=20)
assert packaged.returncode == 0 and 'BROKEN_ONE' in packaged.stdout.decode('utf8') and '─' in packaged.stdout.decode('utf8')
nothing = run()      # started without a terminal, by an agent for example: it says so and ends
assert nothing.returncode and b'needs a terminal' in nothing.stdout
assert run(CLAUDE.replace('a', 'f'), '--once').returncode

t = Windows() if os.name == 'nt' else Posix()
done = 0


def check(name, *words, absent=()):
    global done
    time.sleep(.7)
    text = t.look()
    missing = [w for w in words if w not in text] + ['NOT ' + w for w in absent if w in text]
    if missing:
        t.p.kill()
        raise SystemExit(f'FAILED {name}: {missing}\n{text}')
    done += 1


try:
    t.type('\u00b2')      # a digit to Python, but no number
    time.sleep(1)
    t.type('codex://threads/' + CODEX)
    time.sleep(4)
    check('open a Codex thread', 'ACTIVE: working now', 'PARENT_ONE', 'CHILD_ONE', 'NEEDS ANDON 1')
    t.type('2')
    check('needs andon', 'BROKEN_ONE', 'audit-andon not fired', absent=['CHILD_ONE'])
    t.type('1')
    t.down()
    t.type('m')
    check('read one task', 'STATUS=OPEN', 'esc close')
    t.type('\x1b')
    time.sleep(.5)
    check('escape closed the text', '1 ACTIVE', 'PARENT_ONE', absent=['esc close'])
    t.down()
    t.type('m')
    check('read it again', 'esc close')
    t.type('1')      # a view key leaves the text and the picked task
    time.sleep(.5)
    t.left()
    check('still running', '1 ACTIVE', 'PARENT_ONE', absent=['esc close'])
    t.type('claude --resume ' + CLAUDE)
    time.sleep(4)
    check('open a Claude Code session', 'Made up session', 'CLAUDE_JOB', absent=['PARENT_ONE'])
    t.type('q')
    assert t.end() == 0
    assert set(json.loads(recent.read_text('utf8'))) == {CODEX, CLAUDE} and str(PROGRAM.parent) not in str(recent)
    assert tree() == before, 'the program folder changed'
finally:
    if t.p.poll() is None:
        t.p.kill()
print(f'terminal checks passed: {done}, {sys.platform}, Python {sys.version.split()[0]}')
