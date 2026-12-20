"""Linux bubblewrap. Refuse to run if isolation is unavailable."""
import ctypes as C,errno,os,json,subprocess,sys,tempfile,pathlib,resource,signal
from pathlib import Path
WORKER=Path(__file__).with_name('worker.py').read_text()
def filter_fd(fd):
    lib=C.CDLL('libseccomp.so.2')
    lib.seccomp_init.restype=C.c_void_p
    ctx=C.c_void_p(lib.seccomp_init(0x7fff0000))
    if not ctx: raise RuntimeError('seccomp init')
    try:
        for name in 'socket socketpair ptrace process_vm_writev process_vm_readv mount umount2 setns unshare bpf io_uring_setup open_by_handle_at'.split():
            num=lib.seccomp_syscall_resolve_name(name.encode())
            if num<0 or lib.seccomp_rule_add(ctx,0x50000|errno.EPERM,num,0):
                raise RuntimeError('seccomp rule '+name)
        if lib.seccomp_export_bpf(ctx,fd):raise RuntimeError('seccomp export')
        os.lseek(fd,0,0)
    finally:lib.seccomp_release(ctx)
def run(code,h,f,gap):
    root=Path(sys.prefix).resolve()
    if root in Path.cwd().resolve().parents or root==Path('/') or root==Path('/usr'):
        raise ValueError('Use a dedicated standalone Python installation outside project')
    req=json.dumps(dict(code=code,history=h.to_dict('list'),future=f.to_dict('list'),gap=gap),allow_nan=False).encode()
    with tempfile.TemporaryFile() as b, tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
        filter_fd(b.fileno())
        cmd=['/usr/bin/bwrap','--die-with-parent','--unshare-user','--unshare-pid','--unshare-ipc','--new-session','--cap-drop','ALL',
             '--clearenv','--dev','/dev','--tmpfs','/tmp','--chdir','/tmp','--seccomp',str(b.fileno())]
        for p in ['/usr/lib','/lib','/lib64']:
            if Path(p).exists():cmd+=['--ro-bind',p,p]
        cmd+=['--ro-bind',str(root),'/runtime']
        for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:
            cmd+=['--setenv',k,'1']
        cmd+=['/runtime/bin/'+Path(sys.executable).name,'-IB','-c',
            'import resource;resource.setrlimit(resource.RLIMIT_FSIZE,(65536,65536));resource.setrlimit(resource.RLIMIT_CPU,(90,90));resource.setrlimit(resource.RLIMIT_AS,(4294967296,4294967296))\n'+WORKER]
        result=subprocess.run(cmd,input=req,pass_fds=(b.fileno(),),stdout=out,stderr=err,timeout=120)
        err.seek(0);out.seek(0)
        if result.returncode:raise RuntimeError(err.read(4096).decode(errors='replace'))
        return json.loads(out.read(65537))
