#!/usr/bin/env python3
"""Unapplied R0034 existing-bwrap view constructor; no authority or admission.

The integration owner must receive selected package/source, data custody and
the exact operation separately. This prototype is an engineering instrument.
"""
from pathlib import Path
import contextlib
import os
import stat
import subprocess

PROFILE='chatgpt-pro-private-root-v1'
LOADER='/usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2'
LIBRARY='/usr/lib/x86_64-linux-gnu'
BOOTSTRAP_ENV={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C'}
FORBIDDEN=('/','/usr','/etc','/bin','/sbin','/lib','/lib64','/proc','/dev')

def received_path(value):
    supplied=os.fspath(value)
    path=Path(supplied)
    if path.anchor!='/' or supplied!=str(path) or str(path)!=str(Path(os.path.abspath(path))):
        raise ValueError('bind path must be an exact absolute path')
    for current in (path,*path.parents):
        info=current.lstat()
        if stat.S_ISLNK(info.st_mode):
            raise ValueError('bind ancestry contains a symlink')
    info=path.lstat()
    if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
        raise ValueError('bind source is not a regular file or directory')
    if any(str(path)==p or str(path).startswith(p+'/') for p in FORBIDDEN if p!='/') or str(path) in ('/','/tmp'):
        raise ValueError('bind overlaps immutable runtime or process topology')
    return path

def build(command,*,readonly_roots=(),writable_roots=(),cwd='/',owner_environment=None,profile=None):
    if profile!=PROFILE:
        raise ValueError('explicit candidate profile selection is required; selection is not owner approval')
    if not command or not all(isinstance(x,str) and '\0' not in x for x in command):
        raise ValueError('command must be a nonempty exact string array')
    if command[0] not in ('/usr/bin/python3.13','/usr/bin/bash','/usr/bin/git'):
        raise ValueError('prototype entry supports only the three fixed existing owners/tools')
    readonly=[received_path(x) for x in readonly_roots]
    writable=[received_path(x) for x in writable_roots]
    if len(set(readonly+writable))!=len(readonly+writable):
        raise ValueError('duplicate bind source')
    for ro in readonly:
        for rw in writable:
            if ro.is_relative_to(rw) or rw.is_relative_to(ro):
                raise ValueError('readonly source and writable data custody overlap')
    if cwd!='/':
        current=Path(cwd)
        if current.anchor!='/' or cwd!=str(current) or cwd!=os.path.abspath(cwd) or not any(current==p or current.is_relative_to(p) for p in readonly+writable):
            raise ValueError('cwd is outside explicitly received binds')
    supplied={} if owner_environment is None else dict(owner_environment)
    if supplied:
        raise ValueError('this profile admits no caller environment; store/session inputs use existing explicit owner CLI arguments')
    env={'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C','HOME':'/nonexistent',
         'TMPDIR':'/tmp','PYTHONDONTWRITEBYTECODE':'1','PYTHONNOUSERSITE':'1',
         'PYTHONSAFEPATH':'1',
         'IMPLEMENTAUDIT_PYTHON_PROFILE':PROFILE,'IMPLEMENTAUDIT_PYTHON':'/usr/bin/python3.13'}
    argv=[LOADER,'--inhibit-cache','--library-path',LIBRARY,'/usr/bin/bwrap',
          '--unshare-user','--uid','1000','--gid','1000','--unshare-pid','--unshare-ipc',
          '--unshare-uts','--disable-userns','--assert-userns-disabled',
          '--new-session','--die-with-parent','--tmpfs','/',
          '--ro-bind','/usr','/usr','--ro-bind','/etc','/etc',
          '--symlink','usr/bin','/bin','--symlink','usr/sbin','/sbin',
          '--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64',
          '--proc','/proc','--dev','/dev','--tmpfs','/tmp']
    for path in readonly:argv+=['--ro-bind',str(path),str(path)]
    for path in writable:argv+=['--bind',str(path),str(path)]
    argv+=['--clearenv']
    for key,value in sorted(env.items()):argv+=['--setenv',key,value]
    argv+=['--chdir',cwd,'--remount-ro','/','--',*command]
    return argv,dict(BOOTSTRAP_ENV)

def _held_identity(info):
    return info.st_dev,info.st_ino,info.st_mode,info.st_uid,info.st_gid

@contextlib.contextmanager
def prepare(command,**kwargs):
    """Bind exact received directory capabilities, not a second path lookup.

    This does not seal user-owned source bytes against an outside writer. The
    existing selected-package and owner-source fences remain indispensable.
    """
    argv,env=build(command,**kwargs)
    held=[]
    def acquire(path):
        current=None
        for part in ('/',*Path(path).parts[1:]):
            flags=os.O_RDONLY|os.O_NOFOLLOW|getattr(os,'O_CLOEXEC',0)
            if part!=Path(path).name or Path(path).is_dir():flags|=os.O_DIRECTORY
            descriptor=os.open(part,flags,dir_fd=current)
            info=os.fstat(descriptor)
            before=os.stat(part,dir_fd=current,follow_symlinks=False)
            if _held_identity(info)!=_held_identity(before):
                os.close(descriptor);raise ValueError('bind identity changed during acquisition')
            held.append((current,part,descriptor,_held_identity(info)))
            current=descriptor
        return current
    try:
        index=0;passed=[]
        while index<len(argv):
            if argv[index] in ('--bind','--ro-bind'):
                descriptor=acquire(argv[index+1])
                argv[index]+='-fd';argv[index+1]=str(descriptor);passed.append(descriptor)
                index+=3
            else:index+=1
        def verify():
            for parent,name,descriptor,identity in held:
                if (_held_identity(os.fstat(descriptor))!=identity
                    or _held_identity(os.stat(name,dir_fd=parent,follow_symlinks=False))!=identity):
                    raise ValueError('received bind ancestry changed')
        verify()
        def spawn():
            verify()
            # This is the exact approved entry shape. No caller pass_fds,
            # inherited cwd, shell startup, arbitrary environment or stdio FDs.
            return subprocess.Popen(argv,env=env,cwd='/',close_fds=True,
                pass_fds=tuple(passed),stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,text=True)
        try:
            yield dict(argv=argv,env=env,pass_fds=tuple(passed),verify=verify,spawn=spawn)
        finally:
            # Exception/SystemExit cannot skip the closing identity fence. If
            # this refuses too, Python retains the original body exception as
            # context while the closing refusal remains the current failure.
            verify()
    finally:
        for _,_,descriptor,_ in reversed(held):os.close(descriptor)
