from __future__ import annotations
import hashlib,json
from decimal import Decimal
from .models import Snapshot
from .simulator import simulate

def load_recording(path):
    snapshots=[]
    with open(path,encoding="utf-8") as f:
        for n,line in enumerate(f,1):
            if not line.strip(): continue
            try: obj=json.loads(line); snapshots.append(Snapshot.from_dict(obj))
            except Exception as e: raise ValueError(f"invalid JSONL record on line {n}: {e}") from e
    validate_snapshots(snapshots)
    return snapshots

def validate_snapshots(snapshots):
    seen=set(); last={}
    for s in snapshots:
        if not s.coin or s.source_ms<0 or s.receive_ms<0: raise ValueError("invalid coin or timestamp")
        key=(s.session_id,s.receive_ms)
        if key in seen: raise ValueError(f"duplicate receive timestamp {key}")
        seen.add(key)
        if s.session_id in last and s.receive_ms<last[s.session_id]: raise ValueError("out-of-order receive timestamp")
        last[s.session_id]=s.receive_ms
        if not s.bids or not s.asks: raise ValueError("empty book")
        if any(x.price<=0 or x.size<=0 for x in (*s.bids,*s.asks)): raise ValueError("nonpositive price or size")
        if list(s.bids)!=sorted(s.bids,key=lambda x:x.price,reverse=True) or list(s.asks)!=sorted(s.asks,key=lambda x:x.price): raise ValueError("book levels are not price sorted")
        if s.bids[0].price>=s.asks[0].price: raise ValueError("crossed or locked book")

def evaluate(recording, decision_time, side, quantity, delays, fee_bps=0, max_age=1000, depth_factors=(1,)):
    if max_age<0: raise ValueError("max_age must be nonnegative")
    anchor=max((s for s in recording if s.receive_ms<=decision_time),key=lambda s:s.receive_ms,default=None)
    out=[]
    for delay in delays:
        target=decision_time+delay
        book=max((s for s in recording if s.session_id==(anchor.session_id if anchor else "") and s.receive_ms<=target),key=lambda s:s.receive_ms,default=None) if anchor else None
        for factor in depth_factors:
            row={"scenario_id":f"delay-{delay}-depth-{factor}","decision_ms":decision_time,"execution_ms":target,"delay_ms":delay,"depth_factor":str(factor),"fee_bps":str(fee_bps),"max_age_ms":max_age}
            if anchor is None or book is None: row.update({"status":"unevaluable","reason_codes":["MISSING_BOOK"]})
            else:
                age=target-book.receive_ms; row.update({"status":"ok" if age<=max_age else "unevaluable","snapshot_age_ms":age,"snapshot_receive_ms":book.receive_ms,"session_id":book.session_id,"sequence":book.sequence,"reason_codes":[] if age<=max_age else ["STALE_BOOK"]})
                if age<=max_age:
                    ref=anchor.asks[0].price if side=="buy" else anchor.bids[0].price
                    row.update(simulate(book,side,quantity,ref,fee_bps,factor))
            out.append(row)
    return out

def recording_hash(snapshots):
    payload="\n".join(json.dumps(s.to_dict(),sort_keys=True,separators=(",",":")) for s in snapshots)
    return hashlib.sha256(payload.encode()).hexdigest()
