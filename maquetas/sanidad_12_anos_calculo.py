"""Calculos de sanidad_12_anos.html: 12 variantes del juego y 64 esquinas de parametros. Tarda unos 15 s."""
import sys; sys.path.insert(0, __file__.rsplit('/', 2)[0])
from interfaz import juego
from comparacion import laboratorio as L, ramas
from motor.sensitivity import corner_combinations
from comparacion.escenarios import Environment
from concurrent.futures import ProcessPoolExecutor
Y=[2030,2034,2038]; idx=[[int(p) for p in L.PERIODS].index(y) for y in Y]
def run(env,pp):
    dec=tuple(ramas.Decision(f"d-{n}",n,v,juego.INICIO,None,"F0") for n,v in pp)
    r=L.resolver_financiacion(env,lambda rho:ramas.niveles(dec,rho),False)
    if r.estado!="ejecutable": return None
    p,c,e,d,nom,pr=map(r.world[L.PAIS].series,juego.INDICADORES)
    de=[x/100*y/z for x,y,z in zip(d,nom,pr)]
    return [(p[i],c[i],e[i],de[i],d[i]) for i in idx], bool(r.extrapolacion)
def envs(k):
    if k[0]=='g': return L.entorno(k[1],k[2],k[3])
    b=L.entorno('cohortes_moderada_v2','motor_parametros_v1')
    p=b.parameters if hasattr(b,'parameters') else b[1]
    vals=dict(corner_combinations(p,64))[k[1]]
    return Environment(b.initial,p.with_values(**vals),b.exogenous)
def job(a):
    k,pols=a
    try: env=envs(k)
    except Exception as x: return k,repr(x)
    out=[]
    for pp in pols:
        try: out.append(run(env,pp))
        except Exception as x: out.append(None)
    return k,out
if __name__=='__main__':
    C=juego._core(); P=juego.partidas()['sanidad']
    print('PIB2024',C['gdp_nominal_meur','2024'],'PIB2025',C['gdp_nominal_meur','2025'],'sanidad',P['serie'][-1],'%',100*P['serie'][-1]/C['gdp_nominal_meur','2024'],'s_ig',P['s_ig'],'7%-gap 2024',.07*C['gdp_nominal_meur','2024']-P['serie'][-1],'pob',C['population_jan','2024'])
    names=[]; pols=[()]
    for m in (5000,10000,20000):
        for pago in ('credito','irpf'):
            pp=juego.niveles({'gasto':{'sanidad':m},'impuestos':{'irpf':m} if pago=='irpf' else {}})
            names.append((m,pago)); pols.append(tuple(sorted(pp.items()))); print(names[-1],pp)
    ks=[('g',)+c for c in juego.casos()]+[('c',i) for i in range(64)]
    with ProcessPoolExecutor(6) as ex: res=list(ex.map(job,[(k,pols) for k in ks]))
    for tag in 'gc':
        rr=[r for k,r in res if k[0]==tag and isinstance(r,list) and all(r)]
        print('\n==',tag,'validos',len(rr),'errores',[r for k,r in res if k[0]==tag and not isinstance(r,list)][:2])
        print('base deuda%',[(round(min(r[0][0][j][4] for r in rr),1),round(max(r[0][0][j][4] for r in rr),1)) for j in range(3)], 'base deuda M€',[(round(min(r[0][0][j][3] for r in rr)),round(max(r[0][0][j][3] for r in rr))) for j in range(3)])
        for i,n in enumerate(names,1):
            print(n,'extrapola',any(r[i][1] for r in rr))
            for j,y in enumerate(Y):
                def d(q,rel): 
                    v=[(r[i][0][j][q]-r[0][0][j][q])/(r[0][0][j][q]/100 if rel else 1) for r in rr]
                    return f"{min(v):.2f}..{max(v):.2f} (+{sum(x>0 for x in v)}/{len(v)})"
                print('  ',y,'PIB%',d(0,1),'emp_miles',d(2,0),'cons%',d(1,1),'deudaM€',d(3,0),'deuda_pp',d(4,0))
