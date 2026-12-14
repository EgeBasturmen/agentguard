"""Trusted parser subprocess. Source is data; customer imports never occur."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys

from agentguard.discovery.static_python import StaticLimitError


def memory_limit():
    """Fail closed unless a 512 MiB per-process allocation bound is installed."""
    limit = 512 * 1024 * 1024
    if os.name != 'nt':
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
        return None
    import ctypes
    from ctypes import wintypes as w
    class Basic(ctypes.Structure):
        _fields_ = [('process_time', ctypes.c_longlong), ('job_time', ctypes.c_longlong),
                    ('flags', w.DWORD), ('minimum', ctypes.c_size_t), ('maximum', ctypes.c_size_t),
                    ('active', w.DWORD), ('affinity', ctypes.c_size_t),
                    ('priority', w.DWORD), ('scheduling', w.DWORD)]
    class IO(ctypes.Structure):
        _fields_ = [(name, ctypes.c_ulonglong) for name in ('read_ops','write_ops','other_ops','read_bytes','write_bytes','other_bytes')]
    class Extended(ctypes.Structure):
        _fields_ = [('basic', Basic), ('io', IO), ('process_memory', ctypes.c_size_t),
                    ('job_memory', ctypes.c_size_t), ('peak_process', ctypes.c_size_t), ('peak_job', ctypes.c_size_t)]
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]
    kernel.CreateJobObjectW.restype = w.HANDLE
    kernel.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    kernel.SetInformationJobObject.restype = w.BOOL
    kernel.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    kernel.AssignProcessToJobObject.restype = w.BOOL
    kernel.GetCurrentProcess.restype = w.HANDLE
    kernel.CloseHandle.argtypes = [w.HANDLE]
    handle = kernel.CreateJobObjectW(None, None)
    if not handle:
        raise StaticLimitError()
    info = Extended()
    info.basic.flags = 0x100  # JOB_OBJECT_LIMIT_PROCESS_MEMORY; no ACL relaxation.
    info.process_memory = limit
    if not kernel.SetInformationJobObject(handle, 9, ctypes.byref(info), ctypes.sizeof(info)) or not kernel.AssignProcessToJobObject(handle, kernel.GetCurrentProcess()):
        kernel.CloseHandle(handle)
        raise StaticLimitError()
    return handle  # Deliberately retained for this short-lived process lifetime.


def main():
    try:
        memory_limit()
        payload = sys.stdin.buffer.read(12*1024*1024+1)
        if len(payload) > 12*1024*1024:
            raise StaticLimitError()
        data = json.loads(payload)
        files = {name: base64.b64decode(content, validate=True) for name, content in data['files'].items()}
        from agentguard.discovery.static_python import analyze_files
        if type(data.get('topology',True)) is not bool:raise StaticLimitError()
        result = analyze_files(files, reference=data['reference'],topology=data.get('topology',True))
        if data.get('contracts') is not None:
            from agentguard.discovery.contracts import contract_inventory
            result['contracts']=contract_inventory({'tools':data['contracts']})
        from agentguard.discovery.models import bounded_json
        bounded_json(result)
    except BaseException:
        # No parser exception text, source excerpts or local paths escape.
        result = {'error_code': 'DISCOVERY_BUDGET'}
    sys.stdout.write(json.dumps(result)); sys.stdout.flush()


def bounded_analyze(files, *, reference, runtime=None, topology=True):
    contracts=None
    if runtime is not None:
        from agentguard.discovery.models import bounded_json
        contracts=[{k:v for k,v in row.items() if k in {'connector','contract','document'}} for row in runtime.get('tools',[])]
        bounded_json(contracts,128*1024)
    if type(topology) is not bool:raise StaticLimitError()
    payload = json.dumps(dict(files={k: base64.b64encode(v).decode('ascii') for k,v in files.items()}, reference=reference, contracts=contracts,topology=topology)).encode()
    if len(payload) > 12*1024*1024:
        raise StaticLimitError()
    bootstrap = 'import sys;sys.path.insert(0,' + repr(str(Path(__file__).resolve().parents[2])) + ');from agentguard.discovery.worker import main;main()'
    environment = {k:v for k,v in os.environ.items() if k.upper() in {'SYSTEMROOT','WINDIR','PATH','TEMP','TMP','LANG','LC_ALL'}}
    child = subprocess.Popen([sys.executable, '-B', '-I', '-c', bootstrap], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=environment,
                             cwd=str(Path(__file__).parent))
    try:
        output, _ = child.communicate(payload, timeout=5)
    except BaseException:
        child.kill(); child.communicate()
        raise StaticLimitError() from None
    if child.returncode or len(output) > 256*1024:
        raise StaticLimitError()
    try:
        result = json.loads(output)
        from agentguard.discovery.models import bounded_json
        bounded_json(result)
        if 'error_code' in result:
            raise StaticLimitError()
    except (ValueError, UnicodeError):
        raise StaticLimitError() from None
    return result
