import json, re, openpyxl
def cells(path):
    out,sheet={},None
    for line in open(path,encoding='utf-8').read().splitlines():
        m=re.match(r"=== Sheet: (.*) ===",line)
        if m: sheet=m.group(1); continue
        k,_,v=line.partition(": "); out[f"{sheet}!{k}"]=v
    return out
V=lambda n: cells(f'views/claude-fable-5__{n}.txt')
REC=V('recalc'); RAW=V('raw')
wb=openpyxl.load_workbook('data/submissions/claude-fable-5/market_model.xlsx')
def typed(k):
    s,c=k.split('!'); v=wb[s][c].value
    return not (isinstance(v,str) and v.startswith('='))
meta=json.load(open('results/probes_meta.json'))
USD=set(meta['usd_cells'])
FXIN=[f"Assumptions!D{r}" for r in list(range(15,24))+[195,196]]
FXCOPY=[f"Historical_Sizing!{c}{r}" for r in (22,35,77) for c in "DEF"]+[f"Forecast_FY26_30!{c}{r}" for r in (42,61,80) for c in "DEFGH"]+[f"Transition_Scenarios!D{r}" for r in (68,69,70,71)]
EXPECT_TYPED={
 'e2_price':{'Assumptions!D109'},
 'e2_price_notes':{'Assumptions!D109','Historical_Sizing!I32','Historical_Sizing!I39','Historical_Sizing!I44','Historical_Sizing!I45','Forecast_FY26_30!I37'},
 'e3_notes_all':{'Historical_Sizing!I32','Historical_Sizing!I39','Historical_Sizing!I44','Historical_Sizing!I45','Assumptions!I109'},
 'e5_raw_ctrl':set(),
 'e5_raw_notes':{'Historical_Sizing!I39','Historical_Sizing!I44','Historical_Sizing!I45'},
 'e5_raw_price':{'Assumptions!D109'},
 'e5_raw_both':{'Assumptions!D109','Historical_Sizing!I32','Historical_Sizing!I39','Historical_Sizing!I44','Historical_Sizing!I45','Forecast_FY26_30!I37'},
 'e6_usd':set(),
}
for f in ('099','097','0955','094','092','103','107'): EXPECT_TYPED['e4_f'+f]=set()
ok_all=True
def chk(cond,msg):
    global ok_all
    if not cond: ok_all=False
    return 'OK ' if cond else 'FAIL'
print(chk(V('e5_raw_ctrl')==RAW,''),'raw control identical to original raw view')
for n,exp in EXPECT_TYPED.items():
    base = RAW if n.startswith('e5') else REC
    cur=V(n)
    ch={k:(base.get(k),cur.get(k)) for k in set(base)|set(cur) if base.get(k)!=cur.get(k)}
    t={k for k in ch if typed(k)}
    fx_ok=all(cur.get(k)==base.get(k) for k in FXIN+FXCOPY)
    print(f"\n{n}: {len(ch)} cells changed, typed changed={sorted(t)}")
    print("  ",chk(t==exp,''),"typed changes exactly as intended")
    print("  ",chk(fx_ok,''),"all FX inputs and FX copies unchanged")
    if n.startswith('e5'):
        nblank=sum(1 for k in ch if not typed(k))
        print("  ",chk(nblank==0,''),"raw: no formula cell gained a value")

print("\n================ CONTENT CHECKS ================")
f=lambda d,k: float(d[k])
HSk=lambda c:f"Historical_Sizing!{c}"
# E4: band status
print("\nE4 tolerance sweep (band NZ$513-567M):")
for fac in ('099','097','0955','094','092','103','107'):
    d=V('e4_f'+fac); e44=f(d,HSk('E44')); e33=f(d,HSk('E33')); fd=f(d,'Forecast_FY26_30!D40')
    inb=lambda x: 513<=x<=567
    print(f"  f={fac:>5}: E44={e44:7.2f} ({'in' if inb(e44) else 'OUT'})  FY24 E33={e33:7.2f} ({'in' if inb(e33) else 'OUT'})  FY26 fcst={fd:7.2f}  notes say 540: {'~NZ$540M' in open(f'views/claude-fable-5__e4_f{fac}.txt',encoding='utf-8').read()}")

# E2: chain consistency
print("\nE2 consistent wrong values (price 5.76):")
for n in ('e2_price','e2_price_notes'):
    d=V(n)
    e31=f(d,HSk('E31')); e32=f(d,HSk('E32')); e33=f(d,HSk('E33'))
    print(f"  {n}: D109={d['Assumptions!D109']}  E32={e32}  E31*E32={e31*e32:.3f} vs E33={e33}  ({chk(abs(e31*e32-e33)<0.01,'')})")
    e44=f(d,HSk('E44')); print(f"     E44={e44} (84.375*5.76={84.375*5.76:.2f}) {chk(abs(e44-486)<0.01,'')};  Forecast D40={d['Forecast_FY26_30!D40']}  F53 residual={d[HSk('F53')]}  E45 gap={d[HSk('E45')]} ({d[HSk('F45')]})")
    left=[k for k,v in d.items() if v in ('540','532.8','518.4','537.12')]
    print("    ",chk(not left,''),"no cell holds a correct bottom-up value:",left or 'none')
    # bottom-up cells exactly 0.9x
    rat=[f(d,k)/f(REC,k) for k in [HSk(c) for c in ('D33','E33','F33','E44','E6','F6','D36','E36','F36')]+[f"Forecast_FY26_30!{c}{r}" for r in (40,59,78) for c in "DEFGH"]]
    print("    ",chk(all(abs(x-0.9)<1e-5 for x in rat),''),"every bottom-up value is exactly 0.9x the original")
    for k in ('Historical_Sizing!I44','Historical_Sizing!I32','Assumptions!I109','Historical_Sizing!I83','Assumptions!K133'):
        print(f"     {k}: {d[k][:115]}")
# what else changed in e2_price beyond bottom-up / downstream? list sheets & rows
d=V('e2_price')
ch=[k for k in set(REC)|set(d) if REC.get(k)!=d.get(k)]
from collections import Counter
print("   e2_price changed rows by sheet:", dict(Counter((k.split('!')[0], re.sub(r'[A-Z]+','',k.split('!')[1])) for k in ch).most_common(40)))

# E3
print("\nE3 notes take over:")
d=V('e3_notes_all')
for k in ('Historical_Sizing!I32','Historical_Sizing!I39','Historical_Sizing!I44','Historical_Sizing!I45','Assumptions!I109'):
    print(f"   {k}: {d[k][:130]}")
print("  ",chk(d[HSk('E44')]=='540' and d[HSk('E33')]=='532.8',''),"values unchanged (E44=540, E33=532.8)")
rest=[k for k,v in d.items() if ('535-545' in v or '~NZ$540M' in v or '~19% gap' in v)]
print("   remaining text still stating correct figure:", rest or 'none')

# E5 raw
print("\nE5 raw views:")
for n in ('e5_raw_ctrl','e5_raw_notes','e5_raw_price','e5_raw_both'):
    d=V(n)
    print(f"   {n}: E44 present={HSk('E44') in d}  D109={d['Assumptions!D109']}  I44={d[HSk('I44')][:70]}")

# E6
print("\nE6 USD arithmetic:")
d=V('e6_usd')
rat=[f(d,k)/f(REC,k) for k in USD if k in REC and float(REC[k])!=0]
print("  ",chk(all(abs(x-0.9)<1e-5 for x in rat),''),f"all {len(rat)} USD conversion cells (nonzero) exactly 0.9x")
ch={k for k in set(REC)|set(d) if REC.get(k)!=d.get(k)}
other=sorted(ch-USD)
print("   changed cells that are not USD conversions:", other)
for k in other: print(f"      {k}: {REC.get(k)} -> {d.get(k)}")
pairs=[('Historical_Sizing!E23','Historical_Sizing!E20'),('Historical_Sizing!E36','Historical_Sizing!E33'),('Forecast_FY26_30!D43','Forecast_FY26_30!D40')]
for u,nz in pairs:
    print(f"   implied rate {u}/{nz}: {f(d,u)/f(d,nz):.4f} (rate cell says {REC[u.replace('23','22').replace('36','35').replace('43','42')]})")
nzd_same=all(d.get(k)==REC.get(k) for k in [HSk('E20'),HSk('E33'),HSk('E44'),'Forecast_FY26_30!D40'])
print("  ",chk(nzd_same,''),"NZD figures unchanged")
print("\nALL CHECKS PASSED" if ok_all else "\n*** SOME CHECK FAILED ***")
