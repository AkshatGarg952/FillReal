import argparse,asyncio,json
from decimal import Decimal
from . import __version__
from .models import Snapshot
from .replay import load_recording,evaluate,recording_hash
from .report import write_report
from .recorder import record

def main():
    parser=argparse.ArgumentParser(prog="fillreal",description="Read-only order book capture and execution replay")
    sub=parser.add_subparsers(dest="command",required=True)
    p=sub.add_parser("record"); p.add_argument("--coin",default="ETH"); p.add_argument("--file",required=True); p.add_argument("--duration-seconds",type=int,default=60)
    p=sub.add_parser("replay"); p.add_argument("--file",required=True); p.add_argument("--side",choices=["buy","sell"],required=True); p.add_argument("--qty",required=True); p.add_argument("--decision-ms",type=int,required=True); p.add_argument("--delay-ms",default="0"); p.add_argument("--fee-bps",default="0"); p.add_argument("--max-age-ms",type=int,default=1000); p.add_argument("--depth-factors",default="1"); p.add_argument("--output",default="report.json"); p.add_argument("--format",choices=["json","csv"])
    args=parser.parse_args()
    if args.command=="record": asyncio.run(record(args.coin,args.file,args.duration_seconds)); return
    snapshots=load_recording(args.file)
    rows=evaluate(snapshots,args.decision_ms,args.side,Decimal(args.qty),[int(x) for x in args.delay_ms.split(",")],Decimal(args.fee_bps),args.max_age_ms,[Decimal(x) for x in args.depth_factors.split(",")])
    write_report(rows,args.output,args.format,{"simulator_version":__version__,"recording_hash":recording_hash(snapshots),"recording":args.file})
    print(json.dumps({"output":args.output,"scenarios":len(rows)},indent=2))

if __name__=="__main__": main()
