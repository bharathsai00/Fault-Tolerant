# src/backup.py - Backup replica
import argparse, asyncio, json, time
from src.wal import WAL

class BackupServer:
    def __init__(self, host, port, primary_addr, wal_path):
        self.host=host; self.port=port; self.primary_addr=primary_addr
        self.wal=WAL(wal_path)
        self.balances={}
        self.server=None

    async def start(self):
        self.server = await asyncio.start_server(self.handle_conn, self.host, self.port)
        print(f'Backup listening on {self.host}:{self.port}')
        # replay WAL on startup
        recs = self.wal.replay()
        for r in recs:
            self.apply(r)
        async with self.server:
            await self.server.serve_forever()

    async def handle_conn(self, reader, writer):
        addr = writer.get_extra_info('peername')
        print('Connected from',addr)
        while True:
            line = await reader.readline()
            if not line: break
            try:
                msg = json.loads(line.decode())
            except:
                continue
            t = msg.get('type')
            if t=='HELLO':
                # ignore for demo
                pass
            elif t=='HEARTBEAT':
                # could update liveness
                pass
            elif t=='REPLICATE':
                record = msg.get('record')
                # append to WAL then apply
                self.wal.append(record)
                self.apply(record)
                # ack
                writer.write(json.dumps({'status':'OK'}).encode()+b'\n'); await writer.drain()
        writer.close(); await writer.wait_closed()
        print('Disconnected',addr)

    def apply(self, record):
        user=record['user']; amt=record['amount']
        if record['cmd']=='deposit':
            self.balances[user]=self.balances.get(user,0)+amt
        elif record['cmd']=='withdraw':
            self.balances[user]=self.balances.get(user,0)-amt

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--host',default='127.0.0.1')
    p.add_argument('--port',default=9001,type=int)
    p.add_argument('--primary',default='127.0.0.1:9000')
    p.add_argument('--wal',default='wal_backup.log')
    args=p.parse_args()
    srv=BackupServer(args.host,args.port,args.primary,args.wal)
    try:
        import asyncio
        asyncio.run(srv.start())
    except KeyboardInterrupt:
        print('shutting down backup')
