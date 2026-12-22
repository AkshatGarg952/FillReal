from decimal import Decimal as D
import pytest
from fillreal.models import Snapshot,Level
from fillreal.simulator import simulate
from fillreal.replay import evaluate,load_recording

def book(bids=(("99","10"),),asks=(("100","2"),("101","3"),("103","5")),t=0):
    return Snapshot("ETH",t,t,tuple(Level(D(p),D(s)) for p,s in bids),tuple(Level(D(p),D(s)) for p,s in asks))

def test_worked_buy():
    r=simulate(book(),"buy","10","100","4")
    assert D(r["vwap"])==D("101.8") and D(r["signed_slippage_bps"])==D("180")
    assert D(r["fee"])==D("0.4072") and r["unfilled_qty"]=="0"

def test_partial_and_zero():
    s=book(asks=(("100","2"),))
    r=simulate(s,"buy","5","100"); assert r["filled_qty"]=="2" and r["unfilled_qty"]=="3"
    s=Snapshot("ETH",0,0,s.bids,()); r=simulate(s,"buy","1","100"); assert r["vwap"] is None

def test_sell_direction():
    r=simulate(book(bids=(("99","2"),("98","3")),asks=(("100","1"),)),"sell","5","99")
    assert D(r["vwap"])==D("98.4") and D(r["signed_slippage_bps"])>0

def test_validation_and_no_future_peek(tmp_path):
    rows=load_recording("fixtures/eth.jsonl")
    out=evaluate(rows,10000,"buy","1",[0,250],max_age=1000)
    assert out[0]["snapshot_receive_ms"]==10000 and out[1]["snapshot_receive_ms"]==10250
    with pytest.raises(ValueError): simulate(book(),"buy","0","100")
