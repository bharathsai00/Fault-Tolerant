# src/wal.py - simple write-ahead log
import os, json
from pathlib import Path

class WAL:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch(exist_ok=True)
    def append(self, record: dict):
        with self.path.open('a') as f:
            f.write(json.dumps(record) + '\n')
            f.flush()
            os.fsync(f.fileno())
    def replay(self):
        records = []
        with self.path.open('r') as f:
            for line in f:
                line=line.strip()
                if not line: continue
                records.append(json.loads(line))
        return records
