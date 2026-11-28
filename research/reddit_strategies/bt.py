"""Backtests of the bar-testable strategies from the Reddit list (5-minute bars). See README.md here."""
import pandas as pd, numpy as np
from datetime import time as T
COST=0.0004  # round trip 4 bps (spread+slippage, liquid large caps, no commission)
df=pd.read_pickle('bars5.pkl')  # from fetch.py
df['d']=df.t.dt.date; df['tm']=df.t.dt.time
df=df[~df.d.astype(str).isin(['2026-11-27','2026-07-02','2026-12-24'])]   # half days
rth=df[(df.tm>=T(9,30))&(df.tm<T(16,0))].copy()
pre=df[(df.tm>=T(4,0))&(df.tm<T(9,30))].copy()
post=df[(df.tm>=T(16,0))&(df.tm<T(20,0))].copy()
R={}
def stats(name,rets,note=''):
    r=np.array(rets,dtype=float)
    if len(r)==0: R[name]=dict(n=0); print(name,'n=0'); return
    net=r-COST
    t=net.mean()/(net.std(ddof=1)/np.sqrt(len(net))) if len(net)>1 and net.std()>0 else np.nan
    R[name]=dict(n=len(r),win=(net>0).mean(),gross_bps=r.mean()*1e4,net_bps=net.mean()*1e4,t=t,total_net_pct=net.sum()*100,note=note)
    print(f"{name:42s} n={len(r):4d} win={(net>0).mean():.0%} gross={r.mean()*1e4:6.1f}bp net={net.mean()*1e4:6.1f}bp t={t:5.2f} {note}")

days={}
for (s,d),g in rth.groupby(['sym','d']):
    g=g.reset_index(drop=True)
    if len(g)<70: continue
    days[(s,d)]=g
syms=sorted(rth.sym.unique())
dlist={s:sorted(d for (ss,d) in days if ss==s) for s in syms}
prevclose={}; prevhl={}
for s in syms:
    for a,b in zip(dlist[s][:-1],dlist[s][1:]):
        g=days[(s,a)]; prevclose[(s,b)]=g.c.iloc[-1]; prevhl[(s,b)]=(g.h.max(),g.l.min())
def at(g,hh,mm):  # bar starting at hh:mm
    x=g[g.tm==T(hh,mm)]; return x.iloc[0] if len(x) else None
def vwap(g):
    tp=(g.h+g.l+g.c)/3; return (tp*g.v).cumsum()/g.v.cumsum()

# hourly EMA100 bias (RTH hourly closes)
ema={}
for s in syms:
    h=rth[rth.sym==s].set_index('t').c.resample('1h').last().dropna()
    e=h.ewm(span=100,adjust=False).mean()
    ema[s]=pd.DataFrame({'c':h,'e':e})
def ema_bias(s,ts):
    x=ema[s][ema[s].index< ts - pd.Timedelta(minutes=59)]
    if len(x)<100: return None
    return 1 if x.c.iloc[-1]>x.e.iloc[-1] else -1

# ---- T1 first-hour trend lock
r30,r60,r60e,gz=[],[],[],[]
for (s,d),g in days.items():
    o=g.o.iloc[0]; cl=g.c.iloc[-1]
    b10=at(g,9,55); b1030=at(g,10,25)
    if b10 is None or b1030 is None: continue
    sd=np.sign(b10.c-o); r30.append(sd*(cl/b10.c-1))
    sd6=np.sign(b1030.c-o); r60.append(sd6*(cl/b1030.c-1))
    eb=ema_bias(s,b1030.t)
    if eb is not None and eb==sd6: r60e.append(sd6*(cl/b1030.c-1))
    if (s,d) in prevclose:
        b1530=at(g,15,25)
        if b1530 is not None:
            sg=np.sign(b10.c-prevclose[(s,d)]); gz.append(sg*(cl/b1530.c-1))
stats('T1a first 30m direction, hold 10:00->close',r30)
stats('T1b first 60m direction, hold 10:30->close',r60)
stats('T1c same, only when 1H EMA100 agrees',r60e)
stats('T1d Gao: first 30m (from prev close) -> last 30m',gz)

# ---- T2 agent ORB baseline (15m range, VWAP side, 2% stop/4% tgt, out 15:50) with/without EMA filter
def orb(g,s,use_ema):
    orh=g.h.iloc[:3].max(); orl=g.l.iloc[:3].min(); vw=vwap(g)
    for i in range(3,len(g)):
        if g.tm.iloc[i]>=T(15,30): return None
        c=g.c.iloc[i]; side=0
        if c>orh*1.001 and c>vw.iloc[i]: side=1
        elif c<orl*0.999 and c<vw.iloc[i]: side=-1
        if side:
            if use_ema:
                eb=ema_bias(s,g.t.iloc[i])
                if eb is None or eb!=side: return None
            ent=c; st=ent*(1-0.02*side); tg=ent*(1+0.04*side)
            for j in range(i+1,len(g)):
                hi,lo=g.h.iloc[j],g.l.iloc[j]
                if side==1 and lo<=st: return -0.02
                if side==-1 and hi>=st: return -0.02
                if side==1 and hi>=tg: return 0.04
                if side==-1 and lo<=tg: return 0.04
                if g.tm.iloc[j]>=T(15,50): return side*(g.c.iloc[j]/ent-1)
            return side*(g.c.iloc[-1]/ent-1)
    return None
warm={k:v for k,v in days.items() if ema_bias(k[0],v.t.iloc[-1]) is not None}
a=[x for k,g in warm.items() if (x:=orb(g,k[0],False)) is not None]
b=[x for k,g in warm.items() if (x:=orb(g,k[0],True)) is not None]
stats('T2a ORB 15m + VWAP (agent-like, no rvol)',a,'same days as T2b')
stats('T2b ORB + 1H EMA100 direction filter',b)

# ---- T3 9:45 reversal
rev45,rev45b=[],[]
for (s,d),g in days.items():
    b945=at(g,9,40); b1030=at(g,10,25); b11=at(g,10,55)
    if b945 is None or b1030 is None: continue
    sd=-np.sign(b945.c-g.o.iloc[0])
    rev45.append(sd*(b1030.c/b945.c-1)); rev45b.append(sd*(b11.c/b945.c-1))
stats('T3a 9:45 reversal: fade 9:30-9:45, hold to 10:30',rev45)
stats('T3b 9:45 reversal, hold to 11:00',rev45b)

# helper: generic intraday event trade with time exit and stop
def run(g,i,side,stop,hold):
    ent=g.c.iloc[i]
    for j in range(i+1,min(i+1+hold,len(g))):
        if side==1 and g.l.iloc[j]<=stop: return stop/ent-1
        if side==-1 and g.h.iloc[j]>=stop: return -(stop/ent-1)
        if g.tm.iloc[j]>=T(15,55): break
    j=min(i+hold,len(g)-1); return side*(g.c.iloc[j]/ent-1)

# ---- T4 broken parabolic (5+ green then bearish engulfing) and mirror
p_s,p_l=[],[]
for (s,d),g in days.items():
    grn=(g.c>g.o).values; red=(g.c<g.o).values; last=-99
    for i in range(5,len(g)-1):
        if i-last<6: continue
        if red[i] and grn[i-5:i].all() and g.o.iloc[i]>=g.c.iloc[i-1] and g.c.iloc[i]<=g.o.iloc[i-1]:
            p_s.append(run(g,i,-1,g.h.iloc[i-5:i+1].max(),6)); last=i
        if grn[i] and red[i-5:i].all() and g.o.iloc[i]<=g.c.iloc[i-1] and g.c.iloc[i]>=g.o.iloc[i-1]:
            p_l.append(run(g,i,1,g.l.iloc[i-5:i+1].min(),6)); last=i
stats('T4a parabolic short: 5 green + red engulf, 30m',p_s)
stats('T4b mirror long: 5 red + green engulf, 30m',p_l)

# ---- T5 RSI exhaustion (RSI14 on 5m, computed on continuous RTH series per symbol)
rs_s,rs_l=[],[]
for s in syms:
    x=rth[rth.sym==s].reset_index(drop=True)
    dlt=x.c.diff(); up=dlt.clip(lower=0).ewm(alpha=1/14,adjust=False).mean(); dn=(-dlt.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean()
    x['rsi']=100-100/(1+up/dn)
    for d,g in x.groupby('d'):
        g=g.reset_index(drop=True); armed=0; last=-99
        for i in range(1,len(g)-1):
            if g.rsi.iloc[i-1]>=85: armed=1
            if g.rsi.iloc[i-1]<=15: armed=-1
            if armed==1 and g.c.iloc[i]<g.o.iloc[i] and i-last>6:
                rs_s.append(run(g,i,-1,g.h.iloc[max(0,i-6):i+1].max(),6)); armed=0; last=i
            elif armed==-1 and g.c.iloc[i]>g.o.iloc[i] and i-last>6:
                rs_l.append(run(g,i,1,g.l.iloc[max(0,i-6):i+1].min(),6)); armed=0; last=i
stats('T5a RSI>=85 then first red bar -> short 30m',rs_s,'(90 almost never prints on 5m megacaps)')
stats('T5b RSI<=15 then first green bar -> long 30m',rs_l)

# ---- T6 prior-day high/low stop-hunt reversal
sh_s,sh_l=[],[]
for (s,d),g in days.items():
    if (s,d) not in prevhl: continue
    ph,pl=prevhl[(s,d)]; done_s=done_l=False
    for i in range(1,len(g)-1):
        if g.tm.iloc[i]>=T(15,0): break
        if not done_s:
            w=g.iloc[max(0,i-6):i]
            if (w.h>ph*1.001).any() and g.c.iloc[i]<ph and g.c.iloc[i-1]>=ph*0.999:
                sh_s.append(run(g,i,-1,g.h.iloc[max(0,i-6):i+1].max(),12)); done_s=True
        if not done_l:
            w=g.iloc[max(0,i-6):i]
            if (w.l<pl*0.999).any() and g.c.iloc[i]>pl and g.c.iloc[i-1]<=pl*1.001:
                sh_l.append(run(g,i,1,g.l.iloc[max(0,i-6):i+1].min(),12)); done_l=True
stats('T6a sweep above prev-day high, close back below -> short 60m',sh_s)
stats('T6b sweep below prev-day low, close back above -> long 60m',sh_l)

# ---- T7 VWAP bounce: smart (wick+volume) vs any first touch
vb_smart,vb_any=[],[]
for (s,d),g in days.items():
    vw=vwap(g); avgv=g.v.rolling(20,min_periods=5).mean().shift(1)
    rng=g.h-g.l; body=(g.c-g.o).abs(); lw=np.minimum(g.o,g.c)-g.l; uw=g.h-np.maximum(g.o,g.c)
    last_any=last_s=-99
    for i in range(6,len(g)-1):
        if g.tm.iloc[i]>=T(15,0): break
        above=(g.c.iloc[i-6:i]>vw.iloc[i-6:i]).all(); below=(g.c.iloc[i-6:i]<vw.iloc[i-6:i]).all()
        if above and g.l.iloc[i]<=vw.iloc[i]<=g.h.iloc[i]:
            if i-last_any>6: vb_any.append(run(g,i,1,g.l.iloc[i]*0.999,6)); last_any=i
            if lw.iloc[i]>=2*body.iloc[i] and g.v.iloc[i]>=1.5*avgv.iloc[i] and g.c.iloc[i]>vw.iloc[i] and i-last_s>6:
                vb_smart.append(run(g,i,1,g.l.iloc[i]*0.999,6)); last_s=i
        if below and g.l.iloc[i]<=vw.iloc[i]<=g.h.iloc[i]:
            if i-last_any>6: vb_any.append(run(g,i,-1,g.h.iloc[i]*1.001,6)); last_any=i
            if uw.iloc[i]>=2*body.iloc[i] and g.v.iloc[i]>=1.5*avgv.iloc[i] and g.c.iloc[i]<vw.iloc[i] and i-last_s>6:
                vb_smart.append(run(g,i,-1,g.h.iloc[i]*1.001,6)); last_s=i
stats('T7a VWAP touch in trend (any), 30m',vb_any)
stats('T7b VWAP touch w/ 2x wick + 1.5x vol, 30m',vb_smart)

# ---- T8 rip & dip (5m proxy): bar1 breaks premarket high, bar2 dips, later reclaim of bar1 high
rd=[]
for (s,d),g in days.items():
    p=pre[(pre.sym==s)&(pre.d==d)]
    if len(p)<10: continue
    pmh=p.h.max()
    if g.h.iloc[0]>pmh and g.l.iloc[1]<g.c.iloc[0]:
        for i in range(1,6):
            if g.c.iloc[i]>g.h.iloc[0]:
                stp=g.l.iloc[1:i+1].min(); rd.append(run(g,i,1,stp,12)); break
stats('T8 rip&dip: break PM high, dip, reclaim -> long 60m',rd)

# ---- T9 premarket VWAP reclaim (7:00-9:25), exit 9:35 bar close; ext-hours cost higher
pmr=[]
for s in syms:
    for d in dlist[s]:
        p=pre[(pre.sym==s)&(pre.d==d)].reset_index(drop=True)
        if len(p)<30 or (s,d) not in days: continue
        vw=vwap(p); av=p.v.expanding().mean().shift(1)
        for i in range(3,len(p)):
            if p.tm.iloc[i]<T(7,0): continue
            if (p.c.iloc[i-3:i]<vw.iloc[i-3:i]).any() and p.c.iloc[i-1]<vw.iloc[i-1] and p.c.iloc[i]>vw.iloc[i] and p.v.iloc[i]>2*av.iloc[i]:
                g=days[(s,d)]; pmr.append(g.c.iloc[1]/p.c.iloc[i]-1-0.0006); break
stats('T9 premarket VWAP reclaim on 2x vol -> exit 9:40',pmr,'extra 6bp ext-hours cost')

# ---- T10 after-hours pump on fading volume -> short, cover next open
ah=[]
for s in syms:
    for a,b in zip(dlist[s][:-1],dlist[s][1:]):
        q=post[(post.sym==s)&(post.d==a)].reset_index(drop=True)
        if len(q)<12: continue
        cl=days[(s,a)].c.iloc[-1]; mx=q.c.idxmax()
        if q.c.iloc[mx]/cl-1>0.01 and mx>=3:
            v1=q.v.iloc[:mx+1].mean(); v2=q.v.iloc[mx+1:mx+7].mean() if mx+1<len(q) else 0
            if v2<0.5*v1 and mx+6<len(q):
                ah.append(-(days[(s,b)].o.iloc[0]/q.c.iloc[mx+6]-1)-0.0006)
stats('T10 AH pump >1% then volume halves -> short, cover next open',ah)

# ---- T11 closing-bell grab: 15:00->15:50 down >=0.4%, last bar green -> long overnight / next day
cg_on,cg_d=[],[]
for s in syms:
    for a,b in zip(dlist[s][:-1],dlist[s][1:]):
        g=days[(s,a)]; b15=at(g,15,0); b1550=at(g,15,50); b1555=at(g,15,55)
        if b15 is None or b1550 is None or b1555 is None: continue
        if b1550.o/b15.o-1<=-0.004 and b1555.c>b1555.o and b1555.c>b1550.c:
            g2=days[(s,b)]; cg_on.append(g2.o.iloc[0]/b1555.c-1); cg_d.append(g2.c.iloc[-1]/b1555.c-1)
stats('T11a close grab -> long, exit next open',cg_on)
stats('T11b close grab -> long, exit next close',cg_d)

# ---- T12 big gaps: does it fade? (earnings-day proxy) + bagholder first-bounce on gap downs
fade_frac=[];fade5=[];bb=[]
for (s,d),g in days.items():
    if (s,d) not in prevclose: continue
    pc=prevclose[(s,d)]; gap=g.o.iloc[0]/pc-1
    if abs(gap)>=0.03:
        sd=np.sign(gap); first5=g.c.iloc[0]
        fade_frac.append(1 if sd*(g.c.iloc[-1]-g.o.iloc[0])<0 else 0)
        fade5.append(-np.sign(first5-pc)*(g.c.iloc[-1]/first5-1))
        if gap<=-0.03:
            lowsofar=g.l.iloc[0]
            for i in range(2,len(g)):
                if g.tm.iloc[i]>=T(14,0): break
                lowsofar=min(lowsofar,g.l.iloc[i-1])
                if g.l.iloc[i-1]<=lowsofar and g.c.iloc[i]>g.h.iloc[i-1] and g.c.iloc[i]>g.o.iloc[i]:
                    bb.append(run(g,i,1,lowsofar,100)); break
print('gap>=3% days:',len(fade_frac),' share that faded open->close:',np.mean(fade_frac) if fade_frac else None)
stats('T12a big gap (>=3%): fade the post-gap direction 9:35->close',fade5)
stats('T12b gap down >=3%: first bounce after a flush -> long to close',bb)

# ---- T13 absorption ("MM refill"): vol >=3x avg, range <=0.5x avg range; trade with prior 30m trend
ab=[]
for (s,d),g in days.items():
    av=g.v.rolling(20,min_periods=6).mean().shift(1); ar=(g.h-g.l).rolling(20,min_periods=6).mean().shift(1); last=-99
    for i in range(6,len(g)-1):
        if g.tm.iloc[i]>=T(15,0): break
        if g.v.iloc[i]>=3*av.iloc[i] and (g.h.iloc[i]-g.l.iloc[i])<=0.5*ar.iloc[i] and i-last>6:
            sd=np.sign(g.c.iloc[i]-g.c.iloc[i-6])
            if sd: ab.append(run(g,i,int(sd),g.c.iloc[i]*(1-0.01*sd),6)); last=i
stats('T13 absorption bar -> trade with prior 30m trend, 30m',ab)

import json; json.dump(R,open('results.json','w'),indent=1,default=float)
