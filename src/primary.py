# src/primary.py - Primary server
import argparse, asyncio, json, time
from src.wal import WAL

class PrimaryServer:
    def __init__(self, host, port, backup_addrs, wal_path):
        self.host = host; self.port = port
        self.backup_addrs = backup_addrs
        self.wal = WAL(wal_path)
        self.balances = {}  # simple in-memory state
        self.backup_conns = {}  # addr -> writer
        self.heartbeat_interval = 2.0

    async def start(self):
        server = await asyncio.start_server(self.handle_client, self.host, self.port)
        print(f'Primary listening on {self.host}:{self.port}')
        # connect to backups
        for addr in self.backup_addrs:
            await self.connect_backup(addr)
        # start heartbeat task
        asyncio.create_task(self.heartbeat_loop())
        async with server:
            await server.serve_forever()

    async def connect_backup(self, addr):
        host, port = addr.split(':')
        try:
            reader, writer = await asyncio.open_connection(host, int(port))
            # send a hello message so backup knows primary
            writer.write(json.dumps({'type':'HELLO','from':'primary'}).encode()+b'\n')
            await writer.drain()
            self.backup_conns[addr] = (reader, writer)
            print('Connected to backup', addr)
        except Exception as e:
            print('Could not connect to backup', addr, e)

    async def heartbeat_loop(self):
        while True:
            for addr, (r,w) in list(self.backup_conns.items()):
                try:
                    w.write(json.dumps({'type':'HEARTBEAT','ts':time.time()}).encode()+b'\n')
                    await w.drain()
                except Exception as e:
                    print('Heartbeat failed to', addr, e)
                    del self.backup_conns[addr]
            await asyncio.sleep(self.heartbeat_interval)

    async def replicate(self, record):
        # send to all backups and wait for ack
        acks = 0
        total = len(self.backup_conns)
        if total==0:
            return True
        for addr, (r,w) in list(self.backup_conns.items()):
            try:
                w.write(json.dumps({'type':'REPLICATE','record':record}).encode()+b'\n')
                await w.drain()
                line = await asyncio.wait_for(r.readline(), timeout=2.0)
                if not line: continue
                msg = json.loads(line.decode())
                if msg.get('status')=='OK':
                    acks += 1
            except Exception as e:
                print('Replication to',addr,'failed',e)
        # simple majority check
        success = (acks >= (total//2)+1) if total>0 else True
        return success

    async def handle_client(self, reader, writer):
        addr = writer.get_extra_info('peername')
        print('Client connected', addr)
        while True:
            line = await reader.readline()
            if not line: break
            try:
                req = json.loads(line.decode())
            except:
                writer.write(json.dumps({'error':'bad json'}).encode()+b'\n'); await writer.drain(); continue
            cmd = req.get('cmd')
            user = req.get('user')
            amount = req.get('amount',0)
            if cmd in ('deposit','withdraw'):
                record = {'cmd':cmd,'user':user,'amount':amount,'ts':time.time()}
                # write ahead log
                self.wal.append(record)
                # replicate to backups
                ok = await self.replicate(record)
                if not ok:
                    writer.write(json.dumps({'status':'FAILED','reason':'replication failed'}).encode()+b'\n'); await writer.drain(); continue
                # apply locally
                self.apply(record)
                writer.write(json.dumps({'status':'OK'}).encode()+b'\n'); await writer.drain()
            elif cmd=='balance':
                bal = self.balances.get(user,0)
                writer.write(json.dumps({'status':'OK','balance':bal}).encode()+b'\n'); await writer.drain()
            else:
                writer.write(json.dumps({'error':'unknown command'}).encode()+b'\n'); await writer.drain()
        writer.close(); await writer.wait_closed()
        print('Client disconnected', addr)

    def apply(self, record):
        user = record['user']; amt = record['amount']
        if record['cmd']=='deposit':
            self.balances[user]=self.balances.get(user,0)+amt
        elif record['cmd']=='withdraw':
            self.balances[user]=self.balances.get(user,0)-amt

if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--host',default='127.0.0.1')
    p.add_argument('--port',default=9000,type=int)
    p.add_argument('--backups',default='',help='comma separated host:port list')
    p.add_argument('--wal',default='wal_primary.log')
    args = p.parse_args()
    backup_addrs = [x.strip() for x in args.backups.split(',') if x.strip()]
    srv = PrimaryServer(args.host,args.port,backup_addrs,args.wal)
    try:
        import asyncio
        asyncio.run(srv.start())
    except KeyboardInterrupt:
        print('shutting down primary')
