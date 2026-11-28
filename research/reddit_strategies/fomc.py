import pandas as pd, numpy as np
from datetime import time as T
rows=[('2025-01-29',601.49,600.0399,601.8),('2025-03-19',563.18,565.19,567.01),('2025-05-07',559.235,556.6999,561.23),
('2025-06-18',599.61,599.4,597.46),('2025-07-30',636.705,636.34,634.49),('2025-09-17',659.658,657.83,659.18),
('2025-10-29',688.11,687.61,687.3),('2025-12-10',682.86,684.75,687.46),('2026-01-28',695.09,694.915,695.42),
('2026-03-18',666.71,666.56,661.51),('2026-04-29',710.61,709.088,711.59),('2026-06-17',750.82,746.61,741.02),('2026-07-29',736.37,737.39,729.51)]
df=pd.read_pickle('bars5.pkl'); df=df[df.sym=='SPY']; df['d']=df.t.dt.date.astype(str); df['tm']=df.t.dt.time
for d in ['2026-09-16','2026-10-28']:
    g=df[df.d==d].set_index('tm')
    rows.append((d,g.loc[T(14,0)].o,g.loc[T(14,10)].c,g.loc[T(15,55)].c))
f=pd.DataFrame(rows,columns=['d','o0','c15','close'])
f['first']=f.c15/f.o0-1; f['fade']=-np.sign(f['first'])*(f.close/f.c15-1)-0.0002
print(f.round(5).to_string()); print('n',len(f),'win',(f.fade>0).mean(),'mean bp',f.fade.mean()*1e4,'t',f.fade.mean()/f.fade.std()*np.sqrt(len(f)))
big=f[f['first'].abs()>=0.002]; print('first move>=0.2%: n',len(big),'win',(big.fade>0).mean(),'mean bp',big.fade.mean()*1e4)
f.to_csv('fomc.csv',index=False)
