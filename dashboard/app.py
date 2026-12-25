from pathlib import Path
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dashboard_logic import (ALL,BANDS,EXAMPLES,filter_cube,metrics,repeat_rate,grouped,
                             money,pct,exp_metric,question_answer)

st.set_page_config(page_title="Zippto | Night Owl Analytics",page_icon="📊",layout="wide",initial_sidebar_state="expanded")
HERE=Path(__file__).resolve().parent
NAVY="#142d46"; TEAL="#078e88"; BLUE="#3277ca"; RED="#b64a43"; MUTED="#5b6f83"

st.markdown("""
<style>
.block-container {max-width:1440px;padding-top:2rem;padding-bottom:2rem;}
[data-testid="stMetric"] {background:#f3f7fb;border:1px solid #dce5ed;padding:0.8rem 1rem;border-radius:12px;}
[data-testid="stMetricLabel"],[data-testid="stMetricValue"],[data-testid="stMetricDelta"] {color:#18334c;}
[data-testid="stMetricValue"] {font-size:1.65rem;}
.hero {background:linear-gradient(125deg,#142d46,#1d4d64);color:#fff;border-radius:14px;padding:23px 27px;margin-bottom:18px;}
.hero h1{margin:0!important;font-size:2rem!important;color:white!important;line-height:1.12;}
.hero p{margin:8px 0 0;color:#c8dce7;font-size:0.96rem;}
.hero small{color:#a8dedd;font-weight:600;font-size:0.82rem;}
[data-testid="stSidebar"] {border-right:1px solid #dbe5ed;}
</style>
""",unsafe_allow_html=True)

@st.cache_data
def load():
    return (pd.read_csv(HERE/"dashboard_metrics.csv"),pd.read_csv(HERE/"repeat_counts.csv",keep_default_na=False),
            json.loads((HERE/"summary.json").read_text()))

try:
    cube, repeats, summary=load()
except Exception as exc:
    st.error("Dashboard data files could not be loaded. Check that all files in the dashboard folder were uploaded.")
    st.exception(exc)
    st.stop()

st.markdown("""<div class="hero"><small>INDIA AI OPEN 2026 · BUSINESS ANALYTICS</small>
<h1>Zippto | Night Owl Analytics</h1>
<p>Delivery performance, unit economics and free-delivery experiment · 3 Aug–22 Nov 2026 · INR</p></div>""",unsafe_allow_html=True)

def reset_filters():
    for key,value in {"city":ALL,"store":ALL,"band":ALL,"week":0,"group":ALL}.items(): st.session_state[key]=value
def reset_store():
    st.session_state["store"]=ALL

with st.sidebar:
    st.header("Filter report")
    st.caption("Select a city to drill into its stores. Select All for the full study.")
    city=st.selectbox("City",[ALL]+sorted(cube.city.unique().tolist()),key="city",on_change=reset_store)
    options=[ALL]+sorted(cube.loc[cube.city.eq(city),"store_id"].unique().tolist()) if city!=ALL else [ALL]
    if st.session_state.get("store",ALL) not in options: st.session_state["store"]=ALL
    store=st.selectbox("Store (city drill-down)",options,key="store",disabled=city==ALL)
    band=st.selectbox("Hour band",[ALL]+BANDS,key="band")
    week=st.selectbox("Study week",[0]+list(range(1,17)),format_func=lambda w:ALL if w==0 else f"Week {w:02d}",key="week")
    group=st.selectbox("Experiment group",[ALL,"control","free_delivery"],format_func=lambda g:g if g==ALL else g.replace("_"," ").title(),key="group")
    st.button("Reset filters",on_click=reset_filters,width="stretch")
    st.divider()
    st.caption("Study week 1 starts Aug 3. The experiment begins in week 9. Night = 00:00–03:59 IST.")
    st.caption("Public-safe aggregate dataset; no raw order or customer records.")

f=filter_cube(cube,city,store,band,week,group)
v=metrics(f)
rr,buyers,reps=repeat_rate(repeats,city,store,band,week,group)
scope=" · ".join([f"City: {city}",f"Store: {store}",f"Hour: {band}",f"Week: {week if week else ALL}",f"Group: {group.replace('_',' ')}"])
st.caption(scope)

def millions(x):
    return f"₹{x/1_000_000:,.2f}M" if abs(x)>=1_000_000 else money(x)
def chart(fig,title=None,h=300):
    fig.update_layout(template="plotly_white",height=h,margin=dict(l=5,r=8,t=22,b=8),font=dict(color=NAVY,size=12),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",showlegend=False)
    if title: fig.update_layout(title=title)
    return fig
def show_chart(fig,key,h=300): st.plotly_chart(chart(fig,h=h),width="stretch",key=key)

overview,experiment,chat,method=st.tabs(["Overview","Experiment readout","Ask the data","Methods & evidence"])

with overview:
    row1=st.columns(3); row2=st.columns(3)
    for col,label,val in zip(row1,["Delivered orders","Gross GMV","Average order value"],[f"{int(v['orders']):,}",millions(v["gmv"]),money(v["aov"])]):
        col.metric(label,val)
    for col,label,val in zip(row2,["Contribution / order","Night repeat rate","On-time delivery"],[money(v["margin"]),pct(rr),pct(v["ontime_pct"])]):
        col.metric(label,val)
    st.caption("Contribution follows the cost sheet and includes allocated night-store costs. Night repeat measures only night buyers within the selected scope.")
    if not len(f):
        st.warning("No delivered orders match this selection. Reset filters or choose a different week, hour band or store.")
    else:
        left,right=st.columns([1,1.2])
        with left:
            unit="city" if city==ALL else "store_id"
            st.subheader("Orders by city" if unit=="city" else f"Orders by store · {city}")
            tab=grouped(f,unit).sort_values("orders")
            fig=px.bar(tab,x="orders",y=unit,orientation="h",text_auto=True,color_discrete_sequence=[TEAL],labels={unit:"","orders":"Delivered orders"})
            fig.update_traces(textposition="auto")
            show_chart(fig,"orders_geography",350)
            st.caption("Select a city in the sidebar to drill into its stores.")
        with right:
            st.subheader("Weekly gross GMV")
            tab=grouped(f,"study_week").sort_values("study_week")
            fig=px.line(tab,x="study_week",y="gmv",markers=True,color_discrete_sequence=[BLUE],labels={"study_week":"Study week","gmv":"Gross GMV (INR)"})
            fig.update_xaxes(dtick=1,range=[.75,16.25] if week==0 else None)
            fig.update_yaxes(tickprefix="₹",tickformat=".2s")
            if week==0: fig.add_vline(x=8.5,line_dash="dash",line_color=MUTED)
            show_chart(fig,"weekly_gmv",350)
        left,right=st.columns(2)
        with left:
            st.subheader("Night orders by experiment group")
            n=f[f.hour_band.eq(BANDS[0])]
            if n.empty: st.info("No night deliveries in the selected scope.")
            else:
                tab=grouped(n,"experiment_group")
                tab["experiment_group"]=tab.experiment_group.str.replace("_"," ").str.title()
                fig=px.bar(tab,x="experiment_group",y="orders",text_auto=True,color="experiment_group",color_discrete_map={"Control":TEAL,"Free Delivery":BLUE},labels={"experiment_group":"","orders":"Night orders"})
                show_chart(fig,"night_groups",315)
                st.caption("Order counts respond to filters. Assigned-user lift uses the full experiment population on the next tab.")
        with right:
            st.subheader("Contribution per order by hour band")
            tab=grouped(f,"hour_band")
            tab["hour_band"]=pd.Categorical(tab.hour_band,categories=BANDS,ordered=True);tab=tab.sort_values("hour_band")
            fig=go.Figure(go.Bar(x=tab.hour_band.astype(str),y=tab.margin,marker_color=[RED if x<0 else TEAL for x in tab.margin],text=[money(x) for x in tab.margin],textposition="auto"))
            fig.update_xaxes(title="IST hour band",type="category",categoryorder="array",categoryarray=BANDS)
            fig.update_yaxes(title="INR per delivered order",zeroline=True,zerolinecolor=MUTED)
            show_chart(fig,"band_margin",315)
        st.divider()
        st.subheader("Economics & service detail")
        a,b,c,d=st.columns(4)
        a.metric("Net GMV",millions(v["net_gmv"]))
        b.metric("Refunded GMV %",pct(v["refund_pct"]))
        c.metric("Refund-adjusted margin / order",money(v["adjusted"]))
        d.metric("Allocated night fixed costs",millions(v["store_cost"]))
        tab=grouped(f.assign(day_period=f.hour_band.map(lambda x:"Night" if x==BANDS[0] else "Day")),"day_period")
        display=tab[["day_period","orders","gmv","net_revenue","rider","packaging","store_cost","margin","on_time_pct","refund_pct"]].copy()
        display.columns=["Period","Orders","GMV","Net revenue","Rider cost","Packaging","Store cost","Margin/order","On-time %","Refunded GMV %"]
        st.dataframe(display.round(2),hide_index=True,width="stretch")
        if buyers: st.caption(f"Repeat calculation: {reps:,} repeat night buyers / {buyers:,} night buyers.")

with experiment:
    st.subheader("Randomized free-delivery experiment")
    st.caption("28 Sep–22 Nov 2026. This tab uses the full randomized population, including those with zero night orders, and intentionally does not apply the overview slicers.")
    freq=exp_metric(summary,"night_orders"); cm=exp_metric(summary,"night_variable_contribution")
    c1,c2,c3,c4=st.columns(4)
    c1.metric("Assigned customers",f"{sum(summary['assigned'].values()):,}")
    c2.metric("Night orders/user · control",f"{freq['control']:.4f}")
    c3.metric("Night orders/user · free",f"{freq['free_delivery']:.4f}",f"+{freq['relative_lift_pct']:.2f}%")
    c4.metric("Base variable margin impact/user",money(cm["difference"]))
    st.warning("Night frequency increased, but contribution fell. Do not extend unconditional free delivery; test targeted or paid offers with margin guardrails.")
    tab=pd.DataFrame(summary["experiment_metrics"])
    names={"night_conversion":"Night conversion (proportion)","night_orders":"Night orders / assigned user","night_aov":"Night AOV (INR)","night_variable_contribution":"Base variable margin / assigned user (INR)","night_variable_contribution_refund_adjusted":"Refund-adjusted variable margin / user (INR)","night_contribution":"Base allocated margin / user (INR)","day_orders":"Day orders / assigned user"}
    tab=tab[tab.metric.isin(names)].copy(); tab["metric"]=tab.metric.map(names)
    tab=tab[["metric","control","free_delivery","difference","ci95_low","ci95_high","p_value"]]
    tab.columns=["Metric","Control","Free delivery","Difference","95% CI low","95% CI high","p-value"]
    tab["p-value"]=tab["p-value"].map(lambda p:f"{p:.3g}")
    st.dataframe(tab.round(4),width="stretch",hide_index=True)
    w=pd.DataFrame(summary["experiment_weekly"])
    st.subheader("Novelty: weekly incremental orders per assigned user")
    fig=go.Figure()
    fig.add_trace(go.Scatter(x=w.week,y=w.ci95_high,mode="lines",line=dict(width=0),hoverinfo="skip",showlegend=False))
    fig.add_trace(go.Scatter(x=w.week,y=w.ci95_low,mode="lines",line=dict(width=0),fill="tonexty",fillcolor="rgba(7,142,136,0.18)",name="Pointwise 95% CI",hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=w.week,y=w.difference,mode="lines+markers",line=dict(color=TEAL,width=3),name="Free minus control"))
    fig.add_hline(y=0,line_dash="dash",line_color=MUTED)
    fig.update_xaxes(dtick=1,title="Experiment week");fig.update_yaxes(title="Orders per assigned user")
    show_chart(fig,"weekly_novelty",350)
    st.caption("The lift declines towards zero by week 8. Intervals are pointwise; the earlier paired contrast accounts for repeated customer measurements.")
    with st.expander("Denominator and margin limitations"):
        st.write("The population is 20,902 control and 21,098 free-delivery customers. Fixed costs are accounting allocations, not an incremental causal cost. Buyer-selected AOV is a ratio of totals. See the report for significance and assumptions.")

with chat:
    st.subheader("Ask the data")
    st.caption("Ask a supported natural-language question about the whole dataset or specify a city, study week and Night/Day. This is a deterministic data-backed assistant, not a general-purpose generative model or external API.")
    example=st.selectbox("Try an example",EXAMPLES,key="example")
    use_example=st.button("Ask example",key="ask_example")
    if "messages" not in st.session_state: st.session_state.messages=[]
    if st.button("Clear conversation",key="clear_chat"): st.session_state.messages=[]
    prompt=st.chat_input("Ask about orders, GMV, margin, experiment, repeat rate or forecast",key="chat_input")
    if use_example or prompt:
        q=example if use_example else prompt
        response,table=question_answer(q,cube,repeats,summary)
        st.session_state.messages.append((q,response,table))
    if not st.session_state.messages:
        st.info("Try: Which city has the worst night contribution margin?")
    for msg,response,table in st.session_state.messages:
        with st.chat_message("user"): st.write(msg)
        with st.chat_message("assistant"):
            st.markdown(response)
            if table is not None:
                st.dataframe(table,width="stretch",hide_index=True)

with method:
    st.subheader("Data quality and reproducibility")
    m=summary["audit"]
    q1,q2,q3,q4=st.columns(4)
    q1.metric("Raw records",f"{m['raw_rows']:,}")
    q2.metric("Extra duplicates removed",f"{m['duplicates_removed']:,}")
    q3.metric("Test rows removed",f"{m['test_orders_removed']:,}")
    q4.metric("UTC rows converted",f"{m['utc_rows']:,}")
    st.markdown("""
- **Scope:** cleaned delivered orders, all 16 study weeks. Refunds are linked to the original delivered order; refund timestamps do not extend the calendar.
- **Unit economics:** 22% × (GMV − discount) + delivery fee − rider − packaging − allocated store cost. A separate sensitivity subtracts 22% of refunded GMV.
- **Fixed cost:** 16 night-enabled stores × 56 nights × ₹2,300 = ₹2,060,800. All store-nights had delivered orders in this dataset.
- **Filters & drill-down:** select one city, store, hour band, study week or experiment arm, or All. The repeat-rate lookup was precomputed for those exact combinations.
- **Experiment:** randomized customer-level intention-to-treat. The overview arm counts are not a substitute for the full assigned-user denominator.
- **Privacy:** only aggregated cells and precomputed distinct counts are included; no raw customer IDs, order IDs, credentials or SQL Server connection information.
- **Dashboard architecture:** the original Power BI desktop report is retained privately. This public Streamlit companion implements the same metric definitions.
""")
    st.subheader("Project evidence")
    st.markdown("[GitHub repository](https://github.com/revathikaja952-bot/Zippto-Night-Owl-Analytics) · [PDF report](https://github.com/revathikaja952-bot/Zippto-Night-Owl-Analytics/blob/main/docs/report.pdf) · [12 questions and answers](https://github.com/revathikaja952-bot/Zippto-Night-Owl-Analytics/blob/main/outputs/answer_table.csv)")
    st.subheader("Bonus · Demand forecast")
    st.write(f"Eight-week average = **{summary['forecast_weekly']:,.0f}** night orders per week. Four-week baseline; unchanged-policy assumption. Holdout MAE = {summary['forecast_holdout_mae']:.2f} orders.")
    fore=pd.DataFrame({"Week starting":["23 Nov","30 Nov","7 Dec","14 Dec"],"Forecast night orders":[round(summary["forecast_weekly"])]*4})
    st.dataframe(fore,hide_index=True,width="stretch")
    means=summary["day_means"]
    st.write(f"Day orders/user: night buyers {means['night_buyers']:.4f}; non-night buyers {means['non_night_buyers']:.4f}. This is descriptive, not causal.")
