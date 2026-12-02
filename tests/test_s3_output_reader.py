"""Output-reader cancellation must not emit an unhandled thread error."""
import threading,queue
import pytest
from agentguard.execution.process_io import read_limited
pytestmark=pytest.mark.unit

def test_owner_closes_stream_between_reads_without_reader_thread_error(tmp_path):
    path=tmp_path/'capture';path.write_bytes(b'bounded synthetic output');actual=path.open('rb');entered=threading.Event();release=threading.Event();errors=queue.Queue();destination=bytearray();overflow=threading.Event()
    class Stream:
        @property
        def closed(self):return actual.closed
        def read(self,n):entered.set();assert release.wait(5);return actual.read(n)
        def close(self):actual.close()
    def run():
        try:read_limited(Stream(),100,overflow,destination)
        except Exception as error:errors.put(type(error).__name__)
    worker=threading.Thread(target=run);worker.start()
    try:assert entered.wait(5);actual.close()
    finally:release.set();worker.join(5)
    assert not worker.is_alive() and errors.empty() and not destination and not overflow.is_set()

def test_value_error_on_open_stream_is_not_hidden():
    class Broken:
        closed=False
        def read(self,n):raise ValueError('Synthetic open-stream failure')
        def close(self):self.closed=True
    with pytest.raises(ValueError,match='Synthetic open-stream failure'):read_limited(Broken(),10,threading.Event(),bytearray())
