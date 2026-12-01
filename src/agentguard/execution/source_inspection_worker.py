"""Trusted reader only. Never load customer modules or provider credentials."""
import json
import os
import sys
import threading

def main():
    from agentguard.execution.source_inspection import inspect_source,SourceInspectionError
    timer=threading.Timer(6,lambda:os._exit(2));timer.daemon=True;timer.start()
    try:
        raw=sys.stdin.buffer.read(2*1024*1024+1)
        if len(raw)>2*1024*1024:raise SourceInspectionError('INSPECTION_BUDGET')
        data=json.loads(raw)
        result=inspect_source(data['workspace'],data['runtime'],budget_seconds=data['budget_seconds'])
    except Exception as error:
        code=str(error) if isinstance(error,SourceInspectionError) else 'INSPECTION_FAILED'
        result=dict(error_code=code if code in {'SOURCE_UNSAFE','SOURCE_CHANGED','INSPECTION_BUDGET','INSPECTION_CANCELLED'} else 'INSPECTION_FAILED')
    finally:timer.cancel()
    sys.stdout.write(json.dumps(result));sys.stdout.flush()

if __name__=='__main__':main()
