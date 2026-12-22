"""Hyperliquid public L2 recorder. Does not authenticate or place orders."""
import asyncio,json,time,uuid
from decimal import Decimal
import websockets
from .models import Snapshot,Level
from .replay import validate_snapshots

WS_URL="wss://api.hyperliquid.xyz/ws"

def normalize(payload, coin, receive_ms, session_id, sequence):
    data=payload.get("data",payload)
    levels=data.get("levels")
    if not levels or len(levels)<2: raise ValueError("payload missing two book sides")
    bids=tuple(sorted((Level(Decimal(str(x["px"])),Decimal(str(x["sz"]))) for x in levels[0]),key=lambda x:x.price,reverse=True))
    asks=tuple(sorted((Level(Decimal(str(x["px"])),Decimal(str(x["sz"]))) for x in levels[1]),key=lambda x:x.price))
    return Snapshot(coin,int(data.get("time",receive_ms)),receive_ms,bids,asks,session_id,sequence,payload)

async def record(coin,path,duration=60,url=WS_URL):
    session=str(uuid.uuid4()); seq=0; previous=None; deadline=time.monotonic()+duration
    with open(path,"a",encoding="utf-8") as output:
        while time.monotonic()<deadline:
            try:
                async with websockets.connect(url,ping_interval=20,close_timeout=3) as ws:
                    await ws.send(json.dumps({"method":"subscribe","subscription":{"type":"l2Book","coin":coin}}))
                    while time.monotonic()<deadline:
                        timeout=max(.1,min(5,deadline-time.monotonic()))
                        try: message=await asyncio.wait_for(ws.recv(),timeout=timeout)
                        except asyncio.TimeoutError: continue
                        recv=int(time.time()*1000); payload=json.loads(message)
                        if payload.get("channel")!="l2Book": continue
                        snap=normalize(payload,coin,recv,session,seq); validate_snapshots([snap]); seq+=1
                        canonical=json.dumps(snap.to_dict(),sort_keys=True,separators=(",",":"))
                        if canonical!=previous: output.write(canonical+"\n"); output.flush(); previous=canonical
            except asyncio.CancelledError: raise
            except Exception:
                if time.monotonic()<deadline: await asyncio.sleep(min(2,max(0,deadline-time.monotonic())))
                # Session changes across reconnects so replay cannot bridge the gap.
                session=str(uuid.uuid4()); previous=None
