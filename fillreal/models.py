from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

D = Decimal

@dataclass(frozen=True)
class Level:
    price: Decimal
    size: Decimal

@dataclass(frozen=True)
class Snapshot:
    coin: str
    source_ms: int
    receive_ms: int
    bids: tuple[Level, ...]
    asks: tuple[Level, ...]
    session_id: str = "default"
    sequence: int = 0
    raw: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        def levels(items): return [[str(x.price), str(x.size)] for x in items]
        return {"type":"snapshot", "coin":self.coin, "source_ms":self.source_ms,
                "receive_ms":self.receive_ms,"session_id":self.session_id,"sequence":self.sequence,
                "bids":levels(self.bids),"asks":levels(self.asks),"raw":self.raw}

    @classmethod
    def from_dict(cls, obj: dict[str, Any]) -> "Snapshot":
        def levels(key):
            result=[]
            for row in obj[key]:
                if isinstance(row, dict): p,s=row["px"],row["sz"]
                else: p,s=row
                result.append(Level(D(str(p)),D(str(s))))
            return tuple(result)
        return cls(str(obj["coin"]),int(obj.get("source_ms",obj.get("time",0))),
                   int(obj["receive_ms"]),levels("bids"),levels("asks"),
                   str(obj.get("session_id","default")),int(obj.get("sequence",0)),obj.get("raw"))
