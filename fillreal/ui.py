"""Streamlit interface for offline, read-only FillReal replay."""
from __future__ import annotations
import io, json
from decimal import Decimal
import streamlit as st
from fillreal.replay import load_recording, evaluate, recording_hash

st.set_page_config(page_title="FillReal | Execution Replay", page_icon="📊", layout="wide")
st.title("FillReal")
st.caption("Order book execution replay · Read only · Estimates based on captured snapshots")
st.info("No wallets, credentials, order placement, or connection to f.xyz. Synthetic fixtures are examples, not market data.")

with st.sidebar:
    st.header("Replay inputs")
    uploaded=st.file_uploader("Recording (JSONL)",type=["jsonl","ndjson","txt"])
    fixture=st.checkbox("Use included synthetic ETH fixture",value=uploaded is None)
    side=st.selectbox("Order side",["buy","sell"])
    qty=st.number_input("Order quantity (base units)",min_value=0.00000001,value=1.0,format="%.8f")
    decision=st.number_input("Decision time (receive ms)",min_value=0,value=10000,step=100)
    delays=st.text_input("Execution delays (ms, comma separated)","0,250,500")
    fee=st.number_input("Fee (bps)",min_value=0.0,value=4.0,step=0.5)
    max_age=st.number_input("Maximum snapshot age (ms)",min_value=0,value=1000,step=100)
    depth=st.text_input("Depth factors (comma separated)","1,0.5")

if uploaded is not None:
    raw=uploaded.getvalue().decode("utf-8-sig")
    source_name=uploaded.name
elif fixture:
    with open("fixtures/eth.jsonl",encoding="utf-8") as f: raw=f.read()
    source_name="fixtures/eth.jsonl (synthetic)"
else:
    raw=""; source_name=""

if raw:
    try:
        snapshots=load_recording(io.StringIO(raw)) if False else None
        # load_recording intentionally accepts paths; parse uploads through a temporary file.
        import tempfile, os
        with tempfile.NamedTemporaryFile("w",encoding="utf-8",suffix=".jsonl",delete=False) as f:
            f.write(raw); tmp_path=f.name
        try: snapshots=load_recording(tmp_path)
        finally: os.unlink(tmp_path)
        delay_values=[int(x.strip()) for x in delays.split(",") if x.strip()]
        depth_values=[Decimal(x.strip()) for x in depth.split(",") if x.strip()]
        if not delay_values or not depth_values: raise ValueError("Enter at least one delay and depth factor.")
        rows=evaluate(snapshots,int(decision),side,Decimal(str(qty)),delay_values,Decimal(str(fee)),int(max_age),depth_values)
        metadata={"simulator_version":"0.1.0","recording_hash":recording_hash(snapshots),"recording":source_name}
        st.subheader("Replay results")
        a,b,c=st.columns(3)
        a.metric("Snapshots",len(snapshots)); b.metric("Scenarios",len(rows)); c.metric("Recording SHA-256",metadata["recording_hash"][:16]+"…")
        st.dataframe(rows,use_container_width=True,hide_index=True)
        st.download_button("Download JSON report",json.dumps({"metadata":metadata,"scenarios":rows},indent=2),"fillreal-report.json","application/json")
        import csv
        out=io.StringIO(); keys=list(dict.fromkeys(k for row in rows for k in row)); writer=csv.DictWriter(out,fieldnames=keys); writer.writeheader(); writer.writerows(rows)
        st.download_button("Download CSV report",out.getvalue(),"fillreal-report.csv","text/csv")
    except Exception as exc:
        st.error(f"Could not run replay: {exc}")
else:
    st.warning("Upload a JSONL recording or select the synthetic fixture to begin.")
