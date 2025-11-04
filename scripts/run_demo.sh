#!/bin/bash
# Simple demo script to start backup1, backup2 and primary in separate terminals (Linux)
python3 src/backup.py --port 9001 --wal wal_backup1.log &
sleep 0.5
python3 src/backup.py --port 9002 --wal wal_backup2.log &
sleep 0.5
python3 src/primary.py --port 9000 --backups 127.0.0.1:9001,127.0.0.1:9002 --wal wal_primary.log
