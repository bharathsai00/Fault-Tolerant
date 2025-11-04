# Fault-Tolerant Distributed Banking System (Demo)

This is a **teaching/prototype** implementation of a fault-tolerant distributed banking system.
It demonstrates core ideas: primary-backup replication, write-ahead logging, heartbeats for liveness, and a simple client API.
This is **not production-ready** — it is a simplified educational prototype you can run locally to observe behaviors.

## Features (demo)
- Primary node accepts client transactions (deposit/withdraw/balance)
- Primary replicates transactions to backup nodes and waits for acknowledgements (simple synchronous replication)
- Write-Ahead Log (WAL) on primary and backups for crash recovery
- Heartbeats from primary to backups; backups detect primary failure and can promote a new primary manually (simulation)
- Simple client script to send transactions

## Tech
- Python 3.8+ (asyncio, json, sockets)
- No external dependencies (standard library only)
- Runs locally; multiple terminals to start nodes

## Files
- `src/primary.py` - Primary server (accepts clients, replicates to backups)
- `src/backup.py` - Backup server (receives replication, replies, applies WAL)
- `src/client.py` - Simple client CLI to send transactions
- `src/wal.py` - Simple write-ahead log utility used by nodes
- `scripts/run_demo.sh` - Helper script to run primary + two backups (Linux/macOS)
- `docker-compose.yml` - Example compose (optional)
- `README.md` - This file

## How to run locally (manual)
1. Open three terminals.
2. Start backup nodes first:
   Terminal A:
   ```bash
   python src/backup.py --port 9001 --wal wal_backup1.log --primary 127.0.0.1:9000
   ```
   Terminal B:
   ```bash
   python src/backup.py --port 9002 --wal wal_backup2.log --primary 127.0.0.1:9000
   ```
3. Start primary:
   Terminal C:
   ```bash
   python src/primary.py --port 9000 --backups 127.0.0.1:9001,127.0.0.1:9002 --wal wal_primary.log
   ```
4. Use client to send commands:
   ```bash
   python src/client.py --host 127.0.0.1 --port 9000 deposit alice 100
   python src/client.py --host 127.0.0.1 --port 9000 withdraw alice 30
   python src/client.py --host 127.0.0.1 --port 9000 balance alice
   ```

## Notes
- The replication is synchronous: primary waits for acknowledgements from backups before committing.
- WAL ensures backups can replay on restart.
- Failure handling and automatic leader election are simplified — this demo focuses on replication + WAL.
- For production, use Raft/Paxos libraries and secure channels.

Enjoy experimenting!

