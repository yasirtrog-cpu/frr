import argparse,csv,json,os
from datetime import datetime
from src.core import run_searches

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--queries",nargs="+")
    p.add_argument("--input")
    p.add_argument("--max-results",type=int,default=10)
    p.add_argument("--concurrency",type=int,default=5)
    p.add_argument("--output-dir",default="output")
    a=p.parse_args()
    qs=list(a.queries or [])
    if a.input:
        with open(a.input,encoding="utf-8") as f: qs += [x.strip() for x in f if x.strip()]
    if not qs: qs=[x.strip() for x in input("Product names (comma separated): ").split(",") if x.strip()]
    if not qs: print("No queries supplied."); return
    rows=run_searches(qs,max(1,min(a.max_results,30)),max(1,min(a.concurrency,10)),print)
    os.makedirs(a.output_dir,exist_ok=True); stamp=datetime.now().strftime("%Y%m%d_%H%M%S")
    jp=os.path.join(a.output_dir,"shopfinder_"+stamp+".json")
    cp=os.path.join(a.output_dir,"shopfinder_"+stamp+".csv")
    with open(jp,"w",encoding="utf-8") as f: json.dump(rows,f,ensure_ascii=False,indent=2)
    fields=["query","store","product_title","price","currency","product_url","image_url","payment_gateways_detected","price_source","price_rank_within_currency"]
    with open(cp,"w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for row in rows:
            row=dict(row); row["payment_gateways_detected"]=", ".join(row.get("payment_gateways_detected") or [])
            w.writerow({k:row.get(k) for k in fields})
    print(f"Done: {len(rows)} results\\nJSON: {jp}\\nCSV: {cp}")
    for x in rows[:10]: print(f"{x.get('currency') or ''} {x.get('price') or 'N/A'} | {x.get('product_title')} | {x.get('product_url')}")
if __name__=="__main__": main()
