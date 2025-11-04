# src/client.py - simple client to send commands to primary
import argparse, asyncio, json

async def send(host,port,cmd,user,amount=0):
    reader, writer = await asyncio.open_connection(host,port)
    req={'cmd':cmd,'user':user,'amount':amount}
    writer.write(json.dumps(req).encode()+b'\n')
    await writer.drain()
    line = await reader.readline()
    print('Response:', line.decode().strip())
    writer.close(); await writer.wait_closed()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--host',default='127.0.0.1')
    p.add_argument('--port',default=9000,type=int)
    p.add_argument('cmd',choices=['deposit','withdraw','balance'])
    p.add_argument('user')
    p.add_argument('amount',nargs='?',type=int,default=0)
    args=p.parse_args()
    import asyncio
    asyncio.run(send(args.host,args.port,args.cmd,args.user,args.amount))
