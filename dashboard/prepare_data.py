"""Regenerate public aggregate-only dashboard files from the supplied challenge CSVs.
Run privately: python dashboard/prepare_data.py --raw PATH_TO_DATASET
No raw customer/order IDs are written to the dashboard files.
"""
from pathlib import Path
import argparse, json
import pandas as pd
import numpy as np

START=pd.Timestamp("2026-08-03")
LAUNCH=pd.Timestamp("2026-09-28")
END=pd.Timestamp("2026-11-23")
BANDS=["00-03 Night","04-07","08-11","12-15","16-19","20-23"]
CITIES={"bengaluru":"Bengaluru","bangalore":"Bengaluru","blr":"Bengaluru","mumbai":"Mumbai","bombay":"Mumbai","gurugram":"Gurugram","gurgaon":"Gurugram","hyderabad":"Hyderabad","hyd":"Hyderabad"}
HERE=Path(__file__).resolve().parent

def make(raw, results, destination=HERE):
    raw, results, destination = map(Path,(raw,results,destination))
    destination.mkdir(parents=True,exist_ok=True)
    o=pd.read_csv(raw/"orders.csv")
    a=pd.read_csv(raw/"experiment_assignment.csv")
    s=pd.read_csv(raw/"stores.csv")
    costs=pd.read_csv(raw/"cost_rider_by_hour.csv")
    params=json.loads((raw/"cost_sheet.json").read_text())
    assert o.created_at.str.endswith("Z").eq(o.source_system.eq("legacy_pos")).all()
    audit={"raw_rows":len(o),"utc_rows":int(o.created_at.str.endswith("Z").sum())}
    o["timestamp"]=pd.to_datetime(o.created_at.str.replace("T"," ",regex=False).str.rstrip("Z"),format="%Y-%m-%d %H:%M:%S")+pd.to_timedelta(o.source_system.eq("legacy_pos")*330,unit="m")
    o["city"]=o.city.str.strip().str.lower().map(CITIES)
    assert o.city.notna().all()
    o=o.sort_values(["order_id","source_system"],kind="stable").drop_duplicates("order_id").copy()
    audit["duplicates_removed"]=audit["raw_rows"]-len(o)
    audit["test_orders_removed"]=int(o.is_test.sum())
    o=o[~o.is_test].copy()
    audit["non_test_rows"]=len(o)
    d=o[o.status.eq("DELIVERED")].copy()
    r=o[o.status.eq("REFUNDED")].copy()
    assert r.order_id.str.endswith("-R").all()
    assert r.order_id.str[:-2].isin(d.order_id).all()
    refunds=r.assign(original=r.order_id.str[:-2]).groupby("original").gmv.sum().mul(-1)
    d["refund_gmv"]=d.order_id.map(refunds).fillna(0)
    d["business_date"]=d.timestamp.dt.normalize()
    d["study_week"]=(d.business_date-START).dt.days//7+1
    d["hour"]=d.timestamp.dt.hour
    d["hour_band"]=pd.cut(d.hour,[-1,3,7,11,15,19,23],labels=BANDS).astype(str)
    d=d.merge(a[["customer_id","experiment_group"]],on="customer_id",validate="many_to_one")
    d=d.merge(costs,on="hour",validate="many_to_one")
    d=d.merge(s[["store_id","night_enabled"]],on="store_id",validate="many_to_one")
    assert d.order_id.is_unique and len(d)==316981 and d.study_week.between(1,16).all()
    assert d.delivered_minutes.notna().all() and d.promised_minutes.notna().all()
    d["on_time"]=d.delivered_minutes.le(d.promised_minutes).astype(int)
    d["net_revenue"]=params["gross_margin_on_goods"]*(d.gmv-d.discount)+d.delivery_fee
    d["packaging"]=params["packaging_cost_per_order"]
    d["rider"]=d.rider_cost_per_order
    d["store_cost"]=0.0
    night=d.hour.lt(4)&d.business_date.ge(LAUNCH)
    assert d.loc[night,"night_enabled"].all() and d.loc[d.hour.lt(4),"business_date"].ge(LAUNCH).all()
    fixed=params["night_store_cost_per_store_per_night_inr"]
    cal=pd.MultiIndex.from_product([s.loc[s.night_enabled,"store_id"],pd.date_range(LAUNCH,END-pd.Timedelta(days=1))],names=["store_id","business_date"])
    counts=d.loc[night].groupby(["store_id","business_date"]).size().reindex(cal,fill_value=0)
    # This v1.1 dataset has zero empty nights. Stop if a different dataset has them
    # rather than silently understate store costs in the public aggregate.
    assert (counts>0).all() and len(counts)==896
    d.loc[night,"store_cost"]=fixed/d.loc[night].groupby(["store_id","business_date"]).order_id.transform("size")
    d["base_margin"]=d.net_revenue-d.rider-d.packaging-d.store_cost
    d["adjusted_margin"]=d.base_margin-params["gross_margin_on_goods"]*d.refund_gmv
    d["orders"]=1
    values=["orders","gmv","refund_gmv","on_time","net_revenue","rider","packaging","store_cost","base_margin","adjusted_margin"]
    dims=["city","store_id","study_week","hour_band","experiment_group"]
    cube=d.groupby(dims,as_index=False,observed=True)[values].sum()
    cube.to_csv(destination/"dashboard_metrics.csv",index=False,float_format="%.8f")

    # Explicit precomputed distinct/repeat counts: independent groups cannot be summed.
    # The dashboard supports one selected city/store, one week and one arm, or All.
    n=d.loc[night,["city","store_id","study_week","experiment_group","customer_id"]].copy()
    out=[]
    for geo in ("All","city","store_id"):
        for by_week in (False,True):
            for by_group in (False,True):
                dims=[x for x in (geo if geo!="All" else None,"study_week" if by_week else None,"experiment_group" if by_group else None) if x]
                per=n.groupby(dims+["customer_id"],observed=True).size().rename("order_count").reset_index()
                per["repeater"]=per.order_count.ge(2).astype(int)
                if dims:
                    agg=per.groupby(dims,as_index=False,observed=True).agg(buyers=("customer_id","size"),repeat_buyers=("repeater","sum"))
                else:
                    agg=pd.DataFrame({"buyers":[len(per)],"repeat_buyers":[int(per.repeater.sum())]})
                if geo=="All": agg["geo"]="All"
                else: agg=agg.rename(columns={geo:"geo"})
                agg["geo_level"]=geo
                if not by_week: agg["study_week"]=0
                if not by_group: agg["experiment_group"]="All"
                out.append(agg[["geo_level","geo","study_week","experiment_group","buyers","repeat_buyers"]])
    repeat=pd.concat(out,ignore_index=True)
    repeat.to_csv(destination/"repeat_counts.csv",index=False)
    assert repeat.duplicated(["geo_level","geo","study_week","experiment_group"]).sum()==0
    all_repeat=repeat.query("geo_level=='All' and study_week==0 and experiment_group=='All'").iloc[0]
    assert (all_repeat.buyers,all_repeat.repeat_buyers)==(8968,7687)
    # Full randomized population denominators and weekly experiment estimates from M4 outputs.
    assigned=a.experiment_group.value_counts().to_dict()
    night_orders=n.experiment_group.value_counts().to_dict()
    buyers=n.groupby("experiment_group").customer_id.nunique().to_dict()
    exp=pd.read_csv(results/"experiment_metrics.csv").replace({np.nan:None}).to_dict("records")
    weekly=pd.read_csv(results/"experiment_weekly.csv").to_dict("records")
    weekly_demand=d.loc[night].groupby("study_week").size().tolist()
    p=d[d.business_date.ge(LAUNCH)]
    day_counts=p[p.hour.ge(4)].groupby("customer_id").size().reindex(a.customer_id,fill_value=0)
    night_buyers=set(n.customer_id)
    day_means={"night_buyers":float(day_counts[day_counts.index.isin(night_buyers)].mean()),"non_night_buyers":float(day_counts[~day_counts.index.isin(night_buyers)].mean())}
    summary={"audit":audit,"assigned":assigned,"night_orders":night_orders,"night_buyers":buyers,"store_nights":len(counts),"empty_store_nights":int((counts==0).sum()),"store_cost":float(d.store_cost.sum()),"experiment_metrics":exp,"experiment_weekly":weekly,"weekly_night_demand":weekly_demand,"forecast_weekly":float(np.mean(weekly_demand)),"forecast_holdout_mae":float(np.mean(np.abs(np.array(weekly_demand[6:])-np.mean(weekly_demand[:6])))),"day_means":day_means}
    (destination/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False))
    assert cube.orders.sum()==316981 and abs(cube.gmv.sum()-179631206.2)<.01
    assert abs(cube.store_cost.sum()-2060800)<.01
    assert abs(cube.base_margin.sum()/cube.orders.sum()-86.32)<.01
    assert audit["duplicates_removed"]==3702 and audit["utc_rows"]==102224
    print(f"Verified {len(cube)} aggregate cells, {len(repeat)} distinct-count combinations; no customer/order identifiers in exports.")
    print("All-orders GMV:",cube.gmv.sum(),"store costs:",cube.store_cost.sum(),"night repeat:",all_repeat.repeat_buyers/all_repeat.buyers*100)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--raw",required=True,type=Path)
    p.add_argument("--results",type=Path,default=HERE.parent/"outputs")
    args=p.parse_args()
    make(args.raw,args.results)
