"""P0.2 - Regresiones MCO de DIAGNOSTICO sobre el panel v2.

No son la calibracion del motor ni estimaciones causales: sirven para saber que
parametros estan debilmente identificados. Solo imprime; no escribe ficheros.
Uso (desde la raiz):  python scripts/p0_2_diagnostico.py
"""
import csv,math
R=list(csv.DictReader(open('data/processed/core_v2/core_annual_wide.csv',encoding='utf-8')))
def s(c): return {int(r['year']):float(r[c]) for r in R if r[c]!=''}
def dlog(x): return {y:100*math.log(x[y]/x[y-1]) for y in x if y-1 in x}
def diff(x): return {y:x[y]-x[y-1] for y in x if y-1 in x}
def lag(x): return {y+1:v for y,v in x.items()}
def ols(y,X,years):
    ys=[t for t in sorted(y) if t in years and all(t in x for x in X)]
    A=[[1.0]+[x[t] for x in X] for t in ys]; b=[y[t] for t in ys]; k=len(A[0]);n=len(A)
    M=[[sum(a[i]*a[j] for a in A) for j in range(k)]+[1.0 if i==j else 0 for j in range(k)] for i in range(k)]
    for i in range(k):
        p=M[i][i]; M[i]=[v/p for v in M[i]]
        for r in range(k):
            if r!=i:
                f=M[r][i]; M[r]=[a-f*c for a,c in zip(M[r],M[i])]
    inv=[row[k:] for row in M]
    Xtb=[sum(a[i]*v for a,v in zip(A,b)) for i in range(k)]
    beta=[sum(inv[i][j]*Xtb[j] for j in range(k)) for i in range(k)]
    res=[v-sum(c*a for c,a in zip(beta,r)) for v,r in zip(b,A)]
    s2=sum(e*e for e in res)/(n-k); se=[math.sqrt(s2*inv[i][i]) for i in range(k)]
    mb=sum(b)/n; r2=1-sum(e*e for e in res)/sum((v-mb)**2 for v in b)
    return f"n={n} beta={[round(v,3) for v in beta]} se={[round(v,3) for v in se]} R2={r2:.2f} rmse={math.sqrt(sum(e*e for e in res)/n):.2f}"
ALL=set(range(1996,2026)); X20=ALL-{2020,2021}
g=dlog(s('gdp_real_meur_clv20')); u=s('unemployment_rate_pct'); du=diff(u); e=dlog(s('employment_ths'))
defl=s('hicp_headline_pct'); rate=s('long_rate_10y_pct')
P=dlog(s('gdp_deflator_index_2020'))
yd=s('household_disposable_income_meur'); cn=s('household_consumption_nominal_meur'); c=s('household_consumption_real_meur_clv20')
pc={y:cn[y]/c[y] for y in c}; ydr={y:yd[y]/pc[y] for y in yd if y in pc}
inv=dlog(s('gfcf_real_meur_clv20'))
w=dlog(s('compensation_per_employee_eur')); prod=dlog(s('productivity_per_hour_index_2020')); core=s('hicp_core_pct')
for lab,yrs in [('todo',ALL),('sin 2020-21',X20)]:
    print('=====',lab)
    print('Okun du~g',ols(du,[g],yrs))
    print('empleo~g',ols(e,[g],yrs))
    print('consumo dlogC~dlogYd,C-1',ols(dlog(c),[dlog(ydr)],yrs))
    print('inversion total dlogI~g,dr',ols(inv,[g,diff(rate)],yrs))
    print('salarios w~infl-1,u-1',ols(w,[lag(defl),lag(u)],yrs))
    print('subyacente~core-1,u-1',ols(core,[lag(core),lag(u)],yrs))
    print('general~general-1,u-1',ols(defl,[lag(defl),lag(u)],yrs))
    for n,base in [('gov_vat_meur','household_consumption_nominal_meur'),('gov_pit_meur','compensation_employees_meur'),('gov_cit_meur','gdp_nominal_meur'),('gov_social_contributions_meur','compensation_employees_meur'),('gov_revenue_meur','gdp_nominal_meur')]:
        print('elasticidad',n,ols(dlog(s(n)),[dlog(s(base))],yrs))
    print('vivienda dlogP~g,dr',ols(dlog(s('house_price_index_2015')),[g,diff(rate)],yrs))
    print('alquiler~infl-1',ols(s('hicp_rent_pct'),[lag(defl)],yrs))
def avg(x,a,b):
    v=[x[y] for y in range(a,b+1) if y in x]; return (round(sum(v)/len(v),2),len(v))
for n,x in [('g',g),('prod',prod),('SFA %PIB',{y:100*s('debt_stock_flow_adjustment_meur')[y]/s('gdp_nominal_meur')[y] for y in s('debt_stock_flow_adjustment_meur')}),('tipo implicito',s('implicit_interest_rate_pct')),('defl',P)]:
    for a,b in [(1996,2025),(1996,2007),(2008,2013),(2014,2019),(2022,2025)]: print(n,a,b,avg(x,a,b))
