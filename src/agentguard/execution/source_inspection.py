"""Bounded, data-only Python snapshots. No imports, installs, directory discovery or uploads."""
from contextlib import ExitStack
import hashlib
import os
from pathlib import Path
import stat
import time

class SourceInspectionError(ValueError):
    pass

def _parts(value,*,directory=False):
    from agentguard.environments.adapters import safe_relative
    if directory and value=='.':return []
    if not isinstance(value,str) or '\\' in value or ':' in value:raise SourceInspectionError('SOURCE_UNSAFE')
    safe_relative(value)
    parts=value.split('/')
    if any(p in {'','.','..'} for p in parts):raise SourceInspectionError('SOURCE_UNSAFE')
    if not directory and (not value.endswith('.py') or any(p.startswith('.') for p in parts)):
        raise SourceInspectionError('SOURCE_UNSAFE')
    return parts

def _identity(info):
    return (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns,info.st_nlink)

def _windows_open(path,*,directory):
    """Open reparse objects themselves; deny delete, and deny writes to source files."""
    import ctypes
    from ctypes import wintypes
    import msvcrt
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    create=kernel.CreateFileW
    create.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
    create.restype=wintypes.HANDLE
    close=kernel.CloseHandle;close.argtypes=[wintypes.HANDLE];close.restype=wintypes.BOOL
    handle=create(str(path),0x80 if directory else 0x80000000,3 if directory else 1,None,3,0x00200000|(0x02000000 if directory else 0),None)
    if handle==wintypes.HANDLE(-1).value:raise OSError(ctypes.get_last_error(),'SOURCE_OPEN_DENIED')
    try:return msvcrt.open_osfhandle(handle,os.O_RDONLY|os.O_BINARY)
    except BaseException:close(handle);raise

def read_python_snapshot(workspace,reference,source_dir='.',include_files=(),*,budget_seconds=5,cancel_event=None):
    """Keep all selected handles open; verify identity/metadata and two equal reads.

    POSIX traversal is descriptor-relative with O_NOFOLLOW. Windows reparse-point
    handles are rejected and open directory/file handles deny rename/delete.
    This is finite consistency evidence, not an OS volume snapshot or attestation.
    """
    from agentguard.execution.agent_spec import AgentLaunchSpec,source_digest
    AgentLaunchSpec(reference=reference,source_dir=Path('.'),include_files=list(include_files))
    if type(budget_seconds) not in (int,float) or not 0<budget_seconds<=5:raise SourceInspectionError('INSPECTION_BUDGET')
    deadline=time.monotonic()+budget_seconds
    def check():
        if cancel_event is not None and cancel_event.is_set():raise SourceInspectionError('INSPECTION_CANCELLED')
        if time.monotonic()>=deadline:raise SourceInspectionError('INSPECTION_BUDGET')
    root=Path(workspace).absolute()
    source_parts=_parts(source_dir,directory=True)
    module=reference.split(':')[0].replace('.','/')+'.py'
    names={module,*include_files}
    if len(names)>128:raise SourceInspectionError('INSPECTION_BUDGET')
    for name in names:_parts(name)
    with ExitStack() as stack:
        directories={}
        def open_directory(parts):
            key=tuple(parts)
            if key in directories:return directories[key]
            check()
            if not parts:
                fd=_windows_open(root,directory=True) if os.name=='nt' else os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            else:
                parent=open_directory(parts[:-1])
                fd=_windows_open(root.joinpath(*parts),directory=True) if os.name=='nt' else os.open(parts[-1],os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=parent)
            stack.callback(os.close,fd);info=os.fstat(fd)
            if not stat.S_ISDIR(info.st_mode) or getattr(info,'st_file_attributes',0)&0x400:raise SourceInspectionError('SOURCE_UNSAFE')
            directories[key]=fd;return fd
        open_directory(source_parts)
        def open_file(name):
            parts=source_parts+_parts(name);parent=open_directory(parts[:-1]);check()
            fd=_windows_open(root.joinpath(*parts),directory=False) if os.name=='nt' else os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent)
            stack.callback(os.close,fd);info=os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or getattr(info,'st_file_attributes',0)&0x400:raise SourceInspectionError('SOURCE_UNSAFE')
            if info.st_size>1024*1024:raise SourceInspectionError('INSPECTION_BUDGET')
            return fd,_identity(info),parent,parts[-1]
        # Optional package initializers are the same explicit selection as AgentLaunchSpec.
        absent=[];opened={}
        for depth in range(1,len(module.split('/'))):
            name='/'.join(module.split('/')[:depth])+'/__init__.py'
            try:opened[name]=open_file(name);names.add(name)
            except FileNotFoundError:absent.append(name)
        if len(names)>128:raise SourceInspectionError('INSPECTION_BUDGET')
        for name in sorted(names):
            if name not in opened:opened[name]=open_file(name)
        if len({row[1][:2] for row in opened.values()})!=len(opened):raise SourceInspectionError('SOURCE_UNSAFE')
        if sum(row[1][2] for row in opened.values())>8*1024*1024:raise SourceInspectionError('INSPECTION_BUDGET')
        def verify():
            check()
            for parts,fd in directories.items():
                before=os.fstat(fd)
                info=(root.joinpath(*parts).lstat() if os.name=='nt' or not parts else os.stat(parts[-1],dir_fd=directories[parts[:-1]],follow_symlinks=False))
                if (before.st_dev,before.st_ino)!=(info.st_dev,info.st_ino) or stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0)&0x400:raise SourceInspectionError('SOURCE_CHANGED')
            for name,(fd,before,parent,leaf) in opened.items():
                if _identity(os.fstat(fd))!=before:raise SourceInspectionError('SOURCE_CHANGED')
                if os.name=='nt':
                    # Windows stat(path).ctime can mean creation time while
                    # fstat(fd).ctime means change time (CPython #157671).
                    # Reopen the pathname without following reparse points and
                    # compare all six fields through the same handle API. Keep
                    # the original write/delete-denying handle open throughout.
                    current=_windows_open(root.joinpath(*(source_parts+_parts(name))),directory=False)
                    try:info=os.fstat(current)
                    finally:os.close(current)
                    if not stat.S_ISREG(info.st_mode) or getattr(info,'st_file_attributes',0)&0x400:raise SourceInspectionError('SOURCE_UNSAFE')
                else:info=os.stat(leaf,dir_fd=parent,follow_symlinks=False)
                if _identity(info)!=before:raise SourceInspectionError('SOURCE_CHANGED')
            for name in absent:
                parts=source_parts+_parts(name);parent=open_directory(parts[:-1])
                try:
                    os.stat(root.joinpath(*parts),follow_symlinks=False) if os.name=='nt' else os.stat(parts[-1],dir_fd=parent,follow_symlinks=False)
                except FileNotFoundError:continue
                raise SourceInspectionError('SOURCE_CHANGED')
        def read():
            result={};total=0
            for name,(fd,*_) in sorted(opened.items()):
                check();os.lseek(fd,0,os.SEEK_SET);data=bytearray()
                while True:
                    check();chunk=os.read(fd,min(65536,1024*1024+1-len(data)))
                    if not chunk:break
                    total+=len(chunk)
                    if total>8*1024*1024:raise SourceInspectionError('INSPECTION_BUDGET')
                    data.extend(chunk)
                    if len(data)>1024*1024:raise SourceInspectionError('INSPECTION_BUDGET')
                result[name]=bytes(data)
            return result
        verify();files=read();verify()
        if read()!=files:raise SourceInspectionError('SOURCE_CHANGED')
        verify()
        return files,source_digest(files)

def workspace_identity(workspace):
    """Opaque identity; absolute path is hashed locally, never transmitted."""
    path=Path(workspace).absolute();info=path.lstat()
    if path.is_symlink() or getattr(info,'st_file_attributes',0)&0x400 or not stat.S_ISDIR(info.st_mode):raise SourceInspectionError('SOURCE_UNSAFE')
    canonical=os.path.normcase(str(path.resolve(strict=True)))
    return hashlib.sha256((canonical+'\0'+str(info.st_dev)+'\0'+str(info.st_ino)).encode()).hexdigest()

def inspect_source(workspace,runtime,*,budget_seconds=5,cancel_event=None):
    from agentguard.management.objects import safe_runtime
    value=safe_runtime(runtime,allow_live_models=True)
    if value.agent.transport!='python':raise SourceInspectionError('SOURCE_PROFILE_MANUAL')
    files,fingerprint=read_python_snapshot(workspace,value.agent.reference,value.agent.source_dir,value.agent.include_files,budget_seconds=budget_seconds,cancel_event=cancel_event)
    entries=[dict(path_digest=hashlib.sha256(name.encode()).hexdigest(),content_digest=hashlib.sha256(content).hexdigest(),bytes=len(content)) for name,content in files.items()]
    return dict(artifact_digest=fingerprint,manifest=dict(schema_version=1,file_count=len(entries),total_bytes=sum(len(b) for b in files.values()),files=entries))

def bounded_inspect_source(workspace,runtime,*,budget_seconds=5):
    """Trusted subprocess with a hard parent deadline; no inherited credentials."""
    import json
    import subprocess
    import sys
    if type(budget_seconds) not in (int,float) or not 0<budget_seconds<=5:raise SourceInspectionError('INSPECTION_BUDGET')
    bootstrap='import sys;sys.path.insert(0,'+repr(str(Path(__file__).resolve().parents[2]))+');from agentguard.execution.source_inspection_worker import main;main()'
    environment={k:v for k,v in os.environ.items() if k.upper() in {'SYSTEMROOT','WINDIR','PATH','TEMP','TMP','LANG','LC_ALL'}}
    payload=json.dumps(dict(workspace=str(Path(workspace).absolute()),runtime=runtime,budget_seconds=budget_seconds)).encode()
    child=subprocess.Popen([sys.executable,'-B','-I','-c',bootstrap],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=environment,cwd=str(Path(__file__).parent))
    try:output,_=child.communicate(payload,timeout=budget_seconds+1)
    except subprocess.TimeoutExpired:
        child.kill();child.communicate()
        raise SourceInspectionError('INSPECTION_BUDGET') from None
    except BaseException:
        child.kill();child.communicate();raise
    if len(output)>65536:raise SourceInspectionError('INSPECTION_FAILED')
    try:value=json.loads(output)
    except (ValueError,UnicodeError):raise SourceInspectionError('INSPECTION_FAILED') from None
    if child.returncode or 'error_code' in value:
        code=value.get('error_code')
        raise SourceInspectionError(code if code in {'SOURCE_UNSAFE','SOURCE_CHANGED','INSPECTION_BUDGET','INSPECTION_CANCELLED'} else 'INSPECTION_FAILED')
    return value
