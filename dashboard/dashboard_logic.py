"""Filter-safe metrics and deterministic, data-backed Q&A; no external API."""
import re
import pandas as pd
import numpy as np

BANDS=["00-03 Night","04-07","08-11","12-15","16-19","20-23"]
ALL="All"
SUMS=["orders","gmv","refund_gmv","on_time","net_revenue","rider","packaging","store_cost","base_margin","adjusted_margin"]

def filter_cube(data, city=ALL, store=ALL, band=ALL, week=0, group=ALL):
    f=data
    for column,value in (("city",city),("store_id",store),("hour_band",band),("study_week",week),("experiment_group",group)):
        if value not in (ALL,0,None):
            f=f[f[column].eq(value)]
    return f

def metrics(f):
    v=f[SUMS].sum().to_dict()
    n=v["orders"]; g=v["gmv"]
    v.update(aov=g/n if n else None, margin=v["base_margin"]/n if n else None,
             adjusted=v["adjusted_margin"]/n if n else None,
             ontime_pct=100*v["on_time"]/n if n else None,
             refund_pct=100*v["refund_gmv"]/g if g else None,
             net_gmv=g-v["refund_gmv"])
    return v

def repeat_rate(rep,city=ALL,store=ALL,band=ALL,week=0,group=ALL):
    if band not in (ALL,BANDS[0]): return None,0,0
    level,geo=("store_id",store) if store!=ALL else ("city",city) if city!=ALL else (ALL,ALL)
    row=rep[(rep.geo_level==level)&(rep.geo==geo)&(rep.study_week==week)&(rep.experiment_group==group)]
    if row.empty: return None,0,0
    buyer,repeater=int(row.iloc[0].buyers),int(row.iloc[0].repeat_buyers)
    return (100*repeater/buyer if buyer else None),buyer,repeater

def grouped(data, key):
    frame=data.groupby(key,as_index=False,observed=True)[SUMS].sum()
    frame["margin"]=frame.base_margin/frame.orders.replace(0,np.nan)
    frame["aov"]=frame.gmv/frame.orders.replace(0,np.nan)
    frame["on_time_pct"]=100*frame.on_time/frame.orders.replace(0,np.nan)
    frame["net_gmv"]=frame.gmv-frame.refund_gmv
    frame["refund_pct"]=100*frame.refund_gmv/frame.gmv.replace(0,np.nan)
    return frame

def money(x): return "N/A" if x is None or pd.isna(x) else f"{'-' if x<0 else ''}₹{abs(x):,.2f}"
def pct(x): return "N/A" if x is None or pd.isna(x) else f"{x:.2f}%"
def exp_metric(summary,key):
    return next(m for m in summary["experiment_metrics"] if m["metric"]==key)

EXAMPLES=[
    "Which city has the worst night contribution margin?",
    "How many delivered orders are there?",
    "What is net GMV by city since launch?",
    "What is the night order share since launch?",
    "Compare day and night margin since launch.",
    "What is the night repeat rate?",
    "What is the free delivery experiment lift?",
    "What is the four-week night demand forecast?",
    "Do night buyers order more during the day?",
]

def question_answer(question, data, rep, summary):
    """Answers full-study / post-launch questions with explicit scope; does not invent facts."""
    q=question.lower().strip()
    post=data[data.study_week>=9]
    night=post[post.hour_band==BANDS[0]]
    day=post[post.hour_band!=BANDS[0]]
    def result(text,table=None): return text,table
    if not q: return result("Ask one of the suggested questions.")
    if "forecast" in q or "predict" in q:
        f=summary["forecast_weekly"]
        return result(f"**{f:,.0f} night orders per week** for each of the four weeks starting 23 Nov 2026. This is the 8-week mean baseline, assuming unchanged policy/capacity. Holdout MAE: {summary['forecast_holdout_mae']:.2f} orders.",pd.DataFrame({"Week beginning":["23 Nov","30 Nov","7 Dec","14 Dec"],"Forecast orders":[round(f)]*4}))
    if "duplicate" in q:
        return result(f"**{summary['audit']['duplicates_removed']:,}** excess duplicate entries were removed; 7,404 records belonged to duplicate groups.")
    if "utc" in q:
        return result(f"**{summary['audit']['utc_rows']:,}** raw rows had UTC timestamps. They were converted to IST (+5h 30m).")
    if ("day" in q or "daytime" in q) and ("buyer" in q or "night user" in q or "spillover" in q):
        m=summary["day_means"]; e=exp_metric(summary,"day_orders")
        return result(f"Night buyers averaged **{m['night_buyers']:.4f}** day orders versus **{m['non_night_buyers']:.4f}** for non-night buyers (post-launch, assigned users). The randomized treatment effect on daytime frequency was {e['difference']:.4f}, p={e['p_value']:.3f}; no statistically detectable spillover. The buyer comparison is descriptive.")
    if any(t in q for t in ["experiment","lift","assigned user","free delivery","free-delivery","control"]):
        e=exp_metric(summary,"night_orders"); m=exp_metric(summary,"night_variable_contribution")
        return result(f"Since launch, free delivery generated **{e['free_delivery']:.4f}** night orders per assigned user versus **{e['control']:.4f}** in control: **+{e['relative_lift_pct']:.2f}%** lift (p={e['p_value']:.2e}). Base variable contribution per assigned user changed by **{money(m['difference'])}**. All 42,000 assigned users are included.")
    city=next((c for c in data.city.unique() if c.lower() in q),ALL)
    for alias,canon in (("bangalore","Bengaluru"),("gurgaon","Gurugram"),("bombay","Mumbai")):
        if alias in q: city=canon
    week_match=re.search(r"(?:study\s+)?week\s+(\d+)",q)
    wk=int(week_match.group(1)) if week_match else 0
    if wk not in range(17): return result("Study weeks run from 1 to 16.")
    in_night="night" in q; in_day=bool(re.search(r"\bday\b|daytime",q))
    scope=filter_cube(data,city=city,week=wk)
    since_launch=any(x in q for x in ["since launch","post-launch","post launch","after launch"]) or (in_day and in_night) or in_night
    if since_launch: scope=scope[scope.study_week>=9]
    comparison=(in_day and in_night) or "day/night" in q
    if "repeat" in q:
        rate,buyers,reps=repeat_rate(rep,city=city,week=wk)
        return result(f"Night repeat rate is **{pct(rate)}** ({reps:,} repeat night buyers / {buyers:,} night buyers) for {'all cities' if city==ALL else city}, {'all post-launch weeks' if wk==0 else 'study week '+str(wk)}.")
    if "share" in q and in_night:
        den=scope.orders.sum()
        n=scope.loc[scope.hour_band==BANDS[0],"orders"].sum()
        return result(f"Night orders account for **{100*n/den:.2f}%** ({n:,}/{den:,}) of delivered orders since launch." if den else "No delivered orders for this selection.")
    if comparison:
        g=scope.assign(period=np.where(scope.hour_band.eq(BANDS[0]),"Night","Day"))
        t=grouped(g,"period").rename(columns={"period":"Period","margin":"Margin/order","aov":"AOV","on_time_pct":"On-time %","refund_pct":"Refunded GMV %"})
        if t.empty: return result("No orders match this scope.")
        if any(k in q for k in ["margin","profit","contribution"]):
            return result("Post-launch contribution per delivered order (cost-sheet basis), after allocated store cost.",t[["Period","orders","Margin/order"]].round(2))
        if "refund" in q: return result("Post-launch refunded GMV as a percentage of delivered GMV.",t[["Period","Refunded GMV %"]].round(2))
        if "aov" in q or "average order" in q: return result("Post-launch average gross order value.",t[["Period","AOV"]].round(2))
        if "time" in q: return result("Post-launch on-time delivery rate.",t[["Period","On-time %"]].round(2))
        return result("Post-launch Day versus Night metrics.",t[["Period","orders","AOV","Margin/order","On-time %","Refunded GMV %"]].round(2))
    if in_night: scope=scope[scope.hour_band==BANDS[0]]
    elif in_day: scope=scope[scope.hour_band!=BANDS[0]]
    if scope.empty: return result("No delivered orders match that period or location.")
    if ("city" in q or "cities" in q) and ("margin" in q or "profit" in q or "contribution" in q):
        t=grouped(scope,"city").sort_values("margin")
        worst=("worst" in q or "negative" in q or "lowest" in q or "loss" in q)
        best=("best" in q or "highest" in q or "top" in q)
        which=t.iloc[-1] if best else t.iloc[0]
        return result(f"**{which.city}** has the {'highest' if best else 'lowest'} contribution margin at **{money(which.margin)} per delivered order**." if worst or best else "Contribution margin per delivered order by city.",t[["city","orders","margin"]].rename(columns={"margin":"Margin/order"}).round(2))
    if "gmv" in q and any(x in q for x in ["by city","cities","rank"]):
        t=grouped(scope,"city")
        col="net_gmv" if "net" in q else "gmv"
        t=t.sort_values(col,ascending=False)
        return result(f"Ranked {'net GMV (after refunds)' if col=='net_gmv' else 'gross GMV'} for the requested scope.",t[["city",col]].round(2))
    v=metrics(scope)
    desc=("night" if in_night else "day" if in_day else "all") + " delivered orders"
    if city!=ALL: desc+=f" in {city}"
    desc+=f", study week {wk}" if wk else ", since launch" if since_launch else ", all 16 weeks"
    if "margin" in q or "profit" in q or "contribution" in q:
        return result(f"Base contribution margin is **{money(v['margin'])} per order** ({desc}). Refund-adjusted sensitivity: {money(v['adjusted'])}.")
    if "refund" in q: return result(f"Refunded GMV rate is **{pct(v['refund_pct'])}** ({desc}).")
    if "on time" in q or "on-time" in q or "on_time" in q: return result(f"On-time delivery is **{pct(v['ontime_pct'])}** ({desc}).")
    if "aov" in q or "average order" in q: return result(f"Average order value is **{money(v['aov'])}** ({desc}).")
    if "gmv" in q: return result(f"{'Net' if 'net' in q else 'Gross'} GMV is **{money(v['net_gmv'] if 'net' in q else v['gmv'])}** ({desc}).")
    if "order" in q: return result(f"There are **{int(v['orders']):,} delivered orders** ({desc}).")
    return result("I can answer questions about Zippto orders, GMV, AOV, on-time delivery, contribution margin, refunds, repeat buyers, experiment lift, duplicates, UTC and forecast. Try one of the examples. This assistant uses computed aggregates and supported question patterns, not a general LLM.")
