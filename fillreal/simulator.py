from decimal import Decimal
from .models import Snapshot

D=Decimal

def simulate(snapshot: Snapshot, side: str, quantity: Decimal | str, reference_price: Decimal | str,
             fee_bps: Decimal | str = "0", depth_factor: Decimal | str = "1") -> dict:
    side=side.lower(); qty=D(str(quantity)); ref=D(str(reference_price)); fee_rate=D(str(fee_bps)); factor=D(str(depth_factor))
    if side not in ("buy","sell"): raise ValueError("side must be buy or sell")
    if qty<=0 or ref<=0: raise ValueError("quantity and reference_price must be positive")
    if fee_rate<0 or factor<=0 or factor>1: raise ValueError("fee_bps must be nonnegative and depth_factor in (0, 1]")
    levels=snapshot.asks if side=="buy" else snapshot.bids
    remaining=qty; notional=D(0); filled=D(0)
    for level in levels:
        take=min(remaining,level.size*factor)
        if take>0:
            filled+=take; remaining-=take; notional+=take*level.price
        if remaining==0: break
    vwap=notional/filled if filled else None
    slip=((vwap-ref)/ref*D(10000)) if vwap is not None and side=="buy" else ((ref-vwap)/ref*D(10000) if vwap is not None else None)
    return {"requested_qty":str(qty),"filled_qty":str(filled),"unfilled_qty":str(remaining),
            "fill_ratio":str(filled/qty),"reference_price":str(ref),"vwap":str(vwap) if vwap is not None else None,
            "signed_slippage_bps":str(slip) if slip is not None else None,
            "fee":str(notional*fee_rate/D(10000)),"filled_notional":str(notional),
            "reason_codes":[] if remaining==0 else (["NO_LIQUIDITY"] if filled==0 else ["INSUFFICIENT_DEPTH"])}
