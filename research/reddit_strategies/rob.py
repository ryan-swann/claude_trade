exec(open('bt.py').read().split('# ---- T1 first-hour')[0])
exec(open('bt.py').read().split('# ---- T2 agent ORB')[1].split('warm=')[0].replace("baseline (15m range, VWAP side, 2% stop/4% tgt, out 15:50) with/without EMA filter",""))
import itertools
for span in [50,100,200]:
    for s in syms:
        h=rth[rth.sym==s].set_index('t').c.resample('1h').last().dropna()
        ema[s]=pd.DataFrame({'c':h,'e':h.ewm(span=span,adjust=False).mean()})
    warm={k:v for k,v in days.items() if ema_bias(k[0],v.t.iloc[-1]) is not None and k[1]>=pd.Timestamp('2026-09-24').date()}
    for half,cond in [('Sep24-Oct25',lambda d:d<pd.Timestamp('2026-10-26').date()),('Oct26-Nov26',lambda d:d>=pd.Timestamp('2026-10-26').date())]:
        a=[x for k,g in warm.items() if cond(k[1]) and (x:=orb(g,k[0],False)) is not None]
        b=[x for k,g in warm.items() if cond(k[1]) and (x:=orb(g,k[0],True)) is not None]
        stats(f'EMA{span} {half} ORB all',a); stats(f'EMA{span} {half} ORB aligned',b)
