import pandas as pd, numpy as np, datetime as dt
d=pd.read_csv("/mnt/user-data/uploads/Documents/qqq-trading/long_daily.csv",parse_dates=["Date"]); d=d[d.Date<="2026-12-23"]
P={f:x.sort_values("Date").reset_index(drop=True) for f,x in d.groupby("Fund")}
# separately written: plain loops, Wilder RSI by hand
def run(x,lim=10,slow=200,fast=5,first="2009-01-01",nextopen=False):
    c=x.Close.tolist();o=x.Open.tolist();t=x.Date.tolist();up=dn=None;hold=None;out=[]
    for i in range(1,len(c)):
        g=max(c[i]-c[i-1],0);l=max(c[i-1]-c[i],0)
        up=g if up is None else (up+g)/2; dn=l if dn is None else (dn+l)/2
        if i<slow or t[i]<pd.Timestamp(first): continue
        r=100*up/(up+dn) if up+dn else 50
        if hold is not None and c[i]>sum(c[i-fast+1:i+1])/fast:
            if nextopen:
                if i+1<len(c): out.append((t[hold],t[i],o[i+1]/o[hold+1]-1,hold,i))
            else: out.append((t[hold],t[i],c[i]/c[hold]-1,hold,i))
            hold=None
        if hold is None and r<lim and c[i]>sum(c[i-slow+1:i+1])/slow and c[i]<=sum(c[i-fast+1:i+1])/fast: hold=i
    return pd.DataFrame(out,columns=["buy","sell","g","a","b"])
four=["QQQ","SPY","IWM","DIA"]
def summ(name,fs=four,cost=.0005,**k):
    T=pd.concat([run(P[f],**k).assign(f=f) for f in fs]); n=T.g-cost; m=n.groupby(T.buy.dt.to_period("M")).mean(); print(f"{name:34s} {len(T):4d} trades avg {n.mean():+.3%} win {(n>0).mean():.0%} score {m.mean()/m.std()*len(m)**.5:.2f} worst {n.min():.1%} without best 5 per fund {pd.concat([x.sort_values()[:-5] for _,x in n.groupby(T.f)]).mean():+.3%}"); return T
T=summ("separate code"); summ("costs doubled",cost=.001)
for a in (8,12): summ(f"RSI {a}",lim=a)
for a in (160,240): summ(f"long average {a}",slow=a)
for a in (4,6): summ(f"short average {a}",fast=a)
summ("EFA",["EFA"]); summ("EEM",["EEM"]); summ("trade at next morning's open",nextopen=True); summ("2020 on",first="2020-01-01"); summ("before 2009",first="2000-01-01") if 0 else None
yr=(T.g-.0005).groupby(T.buy.dt.year).agg(["mean","count"]); print((yr*[100,1]).round(2).T.to_string())
# overlap with the weak-close rule, night by night
tot=[]
for f in four:
    x=P[f]; w=(x.High-x.Low); weak=((x.Close-x.Low)/w.where(w>0)).fillna(.5)<.2; nxt=x.Close.shift(-1)/x.Close-1; on=pd.Series(False,index=x.index)
    for r in T[T.f==f].itertuples(): on.iloc[r.a:r.b]=True
    k=(x.Date>="2009-01-01")&nxt.notna(); tot.append(pd.DataFrame({"f":f,"date":x.Date[k],"weak":weak[k],"dip":on[k],"r":nxt[k]}))
N=pd.concat(tot); print("\nnights: both / dip only / weak only / neither"); print(N.groupby(["dip","weak"]).r.agg(["count","mean"]).assign(mean=lambda q:(q["mean"]*100).round(3)))
print("share of dip nights also held by our rule %.0f%%"%(100*N[N.dip].weak.mean()))
# accounts: quarter each, costs, 2009 on and Apr 2021 on
def acct(flag,start):
    m=N[N.date>=start]; o=[]
    for f,g in m.groupby("f"):
        on=flag(g); new=on&~on.shift(fill_value=False); o.append(pd.Series(np.where(on,g.r,0)-new.to_numpy()*.0005,index=g.date))
    a=pd.concat(o,axis=1,sort=True).fillna(0).mean(axis=1); e=(1+a).cumprod(); return f"{e.iloc[-1]-1:+.0%} worst drop {(1-e/e.cummax()).max():.0%} sharpe {a.mean()/a.std()*252**.5:.2f} in market {np.mean([flag(g).mean() for _,g in m.groupby('f')]):.0%}"
for s in ("2009-01-01","2021-04-01"):
    print(s,"| weak close:",acct(lambda g:g.weak,s),"| dip:",acct(lambda g:g.dip,s),"| either:",acct(lambda g:g.weak|g.dip,s))
print("\ncheck: dip nights from the table vs trades", round(N[N.dip].r.sum()*100,1), round(np.sum(T.g)*100,1))
for lo,hi in (("2009-01-01","2017-12-31"),("2018-01-01","2026-12-31")):
    q=N[(N.date>=lo)&(N.date<=hi)]; print(lo[:4],(q.groupby(["dip","weak"]).r.agg(["count","mean"]).assign(mean=lambda z:(z["mean"]*100).round(3))).to_dict("index"))
