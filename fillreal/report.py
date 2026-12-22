import csv,json

def write_report(rows,path,fmt=None,metadata=None):
    fmt=fmt or ("csv" if str(path).lower().endswith(".csv") else "json")
    if fmt=="json":
        with open(path,"w",encoding="utf-8") as f: json.dump({"metadata":metadata or {},"scenarios":rows},f,indent=2)
    elif fmt=="csv":
        keys=[]
        for row in rows:
            for key in row:
                if key not in keys: keys.append(key)
        with open(path,"w",encoding="utf-8",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=keys); writer.writeheader(); writer.writerows(rows)
    else: raise ValueError("format must be json or csv")
