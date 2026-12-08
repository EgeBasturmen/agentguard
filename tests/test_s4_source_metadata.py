"""Native snapshot regression: completed metadata changes are not in-flight drift."""
import os
import threading
from pathlib import Path

import pytest

from agentguard.execution import source_inspection as source

pytestmark = pytest.mark.integration


def aged_source(root):
    root.mkdir(exist_ok=True)
    path = root / 'agent.py'
    path.write_bytes(b'class Agent: pass\n')
    if os.name == 'nt':
        import ctypes
        import msvcrt
        from ctypes import wintypes as w
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.SetFileTime.argtypes = [w.HANDLE, ctypes.POINTER(w.FILETIME), ctypes.c_void_p, ctypes.c_void_p]
        kernel.SetFileTime.restype = w.BOOL
        fd = os.open(path, os.O_RDWR | os.O_BINARY)
        try:
            ticks = 125911584000000000
            birth = w.FILETIME(ticks & 0xffffffff, ticks >> 32)
            if not kernel.SetFileTime(msvcrt.get_osfhandle(fd), ctypes.byref(birth), None, None):
                raise OSError(ctypes.get_last_error(), 'SYNTHETIC_METADATA_SETUP_FAILED')
        finally:
            os.close(fd)
    else:
        os.utime(path, ns=(1000000000000000000, 1000000000000000000))
    return path


def test_completed_metadata_change_before_snapshot_remains_readable(tmp_path):
    path = aged_source(tmp_path)
    with path.open('rb') as f:
        by_fd, by_path = os.fstat(f.fileno()), path.stat()
        assert os.path.samestat(by_fd, by_path)
        # This intentionally does not equate Windows pathname ctime with fstat ctime.
        assert by_fd.st_size == by_path.st_size
    first, digest = source.read_python_snapshot(tmp_path, 'agent:Agent')
    second, again = source.read_python_snapshot(tmp_path, 'agent:Agent')
    assert first == second == {'agent.py': b'class Agent: pass\n'} and digest == again


@pytest.mark.parametrize('operation', ['rewrite', 'replace', 'hardlink', 'workspace_replace'])
def test_native_concurrent_mutation_is_denied_or_snapshot_rejected(tmp_path, monkeypatch, operation):
    root = tmp_path / 'workspace'
    target = aged_source(root)
    replacement = tmp_path / 'replacement.py'
    replacement.write_bytes(b'class Different: pass\n')
    requested, completed = threading.Event(), threading.Event()
    outcomes = []

    def mutate():
        if not requested.wait(10):
            outcomes.append('not_requested')
            completed.set()
            return
        try:
            if operation == 'rewrite':
                target.write_bytes(b'class Different: pass\n')
            elif operation == 'replace':
                os.replace(replacement, target)
            elif operation == 'hardlink':
                os.link(target, root / 'alias.py')
            else:
                root.rename(tmp_path / 'moved_workspace')
            outcomes.append('changed')
        except PermissionError:
            outcomes.append('denied')
        finally:
            completed.set()

    native_read = os.read
    triggered = False

    def read(fd, count):
        nonlocal triggered
        if not triggered:
            triggered = True
            requested.set()
            assert completed.wait(10), 'SYNTHETIC_MUTATION_NOT_COMPLETED'
        return native_read(fd, count)

    worker = threading.Thread(target=mutate)
    worker.start()
    monkeypatch.setattr(source.os, 'read', read)
    accepted = None
    try:
        try:
            accepted = source.read_python_snapshot(root, 'agent:Agent')
        except (source.SourceInspectionError, OSError):
            pass
    finally:
        requested.set()
        worker.join(10)
    assert not worker.is_alive() and triggered
    assert outcomes in (['changed'], ['denied'])
    if outcomes == ['changed']:
        assert accepted is None
    else:
        assert accepted is not None and accepted[0] == {'agent.py': b'class Agent: pass\n'}


def test_snapshot_closes_all_opened_handles(tmp_path, monkeypatch):
    aged_source(tmp_path)
    if os.name == 'nt':
        native = source._windows_open
        handles = []

        def opened(*args, **kwargs):
            fd = native(*args, **kwargs)
            handles.append(fd)
            return fd

        monkeypatch.setattr(source, '_windows_open', opened)
        source.read_python_snapshot(tmp_path, 'agent:Agent')
        assert handles
        for fd in handles:
            with pytest.raises(OSError):
                os.fstat(fd)
    else:
        source.read_python_snapshot(tmp_path, 'agent:Agent')
        # No held descriptor may prevent the fixture from being moved after return.
        (tmp_path / 'agent.py').rename(tmp_path / 'moved.py')


def test_unverified_hardlinked_source_cannot_publish_discovery(tmp_path):
    from test_s3_source_inspection import prepared
    from agentguard.management.store import AccessError
    s, owner, project, runner, request = prepared(tmp_path)
    root = tmp_path / 'source'
    target = aged_source(root)
    os.link(target, root / 'alias.py')
    operation = s.request_source_inspection(owner, project, **request)
    s.claim_source_inspection(runner['runner_token'], session='b' * 32, workspace_id='a' * 64)
    with pytest.raises(source.SourceInspectionError):
        source.inspect_source(root, request['runtime'])
    with pytest.raises(AccessError):
        s.connect(owner, project, 'Unverified source', request['runtime'], source_inspection=operation['id'], source_draft=request['source_draft'])
    with s.status_db() as db:
        assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_revision'").fetchone()[0] == 0
        assert db.execute('SELECT count(*) FROM jobs').fetchone()[0] == 0


def test_recovery_hmac_rejected_after_completed_source_metadata_change(tmp_path):
    import json
    from test_s4_discovery import setup_discovery
    from agentguard.management.operator_recovery import EVIDENCE, signed, verify
    from agentguard.management.store import AccessError
    aged_source(tmp_path / 'source')
    s, owner, project, runner, request = setup_discovery(tmp_path)
    operation = s.request_discovery(owner, project, **request)
    assert operation['authorizes_release'] is operation['behavioral_evidence'] is False
    with s.db() as db:
        value = s._discovery_load(db, project, operation['id'], 'operation')
        recovery = signed(s, value, EVIDENCE)
        assert verify(s, recovery, EVIDENCE) == value
        value['seal'] = recovery['mac']
        db.execute('UPDATE objects SET payload=? WHERE id=?', (json.dumps(value), operation['id']))
    with pytest.raises(AccessError, match='DISCOVERY_RECORD_UNVERIFIED'):
        s.discovery_operation(owner, project, operation['id'])
    with s.status_db() as db:
        assert db.execute("SELECT count(*) FROM objects WHERE kind='discovery_revision'").fetchone()[0] == 0
        assert db.execute('SELECT count(*) FROM jobs').fetchone()[0] == 0
