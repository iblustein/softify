"""Single Linux fixture. No job data, secrets or executable input."""
import ctypes
import errno
import os
import signal
import socket
import sys
import time

def restrict():
    if os.geteuid()==0 or set(os.environ)-{"LC_CTYPE"}:
        raise PermissionError()
    signal.alarm(6)
    lib=ctypes.CDLL(None,use_errno=True)
    if lib.prctl(38,1,0,0,0) or lib.prctl(1,signal.SIGKILL,0,0,0):
        raise OSError()
    # Linux Landlock v3+: all file operations restricted to this attempt.
    mask=ctypes.c_ulonglong(0x7fff)
    rules=lib.syscall(444,ctypes.byref(mask),8,0)
    parent=os.open(".",os.O_PATH)
    entry=(ctypes.c_uint64*2)(0x7ffe,parent)
    if rules<0 or lib.syscall(445,rules,1,ctypes.byref(entry),0) or lib.syscall(446,rules,0):
        raise PermissionError()
    os.close(parent)
    os.close(rules)

def main():
    sc=ctypes.CDLL("libseccomp.so.2")
    sc.seccomp_init.restype=ctypes.c_void_p
    ctx=ctypes.c_void_p(sc.seccomp_init(0x7fff0000))
    if not ctx:raise PermissionError()
    for n in (b"socket",b"connect",b"execve",b"execveat",b"clone",b"clone3",b"fork",b"vfork",b"ptrace",b"process_vm_readv",b"process_vm_writev"):
        num=sc.seccomp_syscall_resolve_name(n)
        if num<0 or sc.seccomp_rule_add(ctx,0x50000|errno.EPERM,num,0):
            raise PermissionError()
    restrict()
    if sc.seccomp_load(ctx):raise PermissionError()
    try:os.listdir("..")
    except PermissionError:pass
    else:raise PermissionError()
    try:socket.socket()
    except PermissionError:pass
    else:raise PermissionError()
    for _ in range(6):
        print("checkpoint",flush=True)
        if sys.stdin.buffer.readline(4)!=b"go\n":return
        time.sleep(.2)
    with open("proof","xb") as f:
        f.write(b"fixture complete\n")
        f.flush()
        os.fsync(f.fileno())
    print("done",flush=True)

if __name__=="__main__":
    main()
