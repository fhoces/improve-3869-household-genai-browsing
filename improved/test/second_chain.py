"""MADE-UP DATA, FOR EXECUTION ONLY. A second implementation of the whole chain, written by the second checker without reusing the code:
plain dictionaries for the variables, instrumental variables with a full matrix of cell dummies for the estimates. It compares the households
kept, 20 estimates, 20 clustered errors and 20 counts, for the default and each switch, on two made-up panels (dense and sparse).
Only passed or failed is printed.   python3 second_chain.py <empty scratch folder>"""
import sys, os, csv, math, random, itertools
from collections import defaultdict as dd
import numpy as np, pandas as pd
T0_=sys.argv[1]; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","code"))
import run_all
from settings import OPTIONS, DEFAULTS
def panel(PANEL,SEED,SIZE,EMPTY):
    T=os.path.join(T0_,PANEL)
    rnd=random.Random(SEED); R=np.random.default_rng(77)
    D=os.path.join(T,"data"); os.makedirs(D+"/visits",exist_ok=True)
    sites={"alpha.com":("productive",5,"c1"),"beta.org":("productive",1,"c1"),"gam.co.uk":("leisure",4,"c2"),"vid.net":("leisure",0,"c2"),
     "mail.alpha.com":("mixed",4,"c3"),"soc.io":("mixed",2,"c3"),"cdn.net":("ad",0,"c4"),"jobs.com":("productive",4,"c4"),"game.com":("leisure",3,"c1"),
     "openai.com":("leisure",5,"c4")}
    form=lambda d:rnd.choice([f"https://www.{d}/a?b=c",f"HTTP://{d.upper()}:443/x",f"{d}/path",f"https://deep.sub.{d}/"])
    hosts=list(sites); N=SIZE; V=[]; demo=[]; mach=[]; inc={};ag={};me={}
    for i in range(N):
        inc[i]=rnd.choice([1,2,7,8]); ag[i]=rnd.choice([18,30,65]); me[i]=rnd.choice(["A","B","C","Z%d"%i if i%97==0 else "A"])
        mach.append((i,int(i%41==0)))
        demo.append((i,"2021-03-01",rnd.randint(1,8),40,"B"))
        demo.append((i,"2022-11-30","" if i%53==0 else inc[i],ag[i],"" if i%59==0 else me[i]))
        demo.append((i,"2022-12-01",3,55,"Q"))
        p=R.dirichlet(np.full(len(hosts)+1,.35)); adopt=rnd.random()<.25+.4*p[0]; lev=R.normal(7,1)
        for y in (2021,2022,2023,2024,2025):
            for m in range(1,13):
                if y==2021 and i%13==0 and m<9: continue
                if y>=2023 and i%17==0: continue
                if y==2022 and m==12 and i%17==0: continue
                if y in(2022,2024) and (i*7+m//3+y)%19==0: continue
                for h,s in zip(hosts+["nolabel.xyz"],p):
                    if h=="openai.com" and not (adopt and (y,m)>=(2022,12)) and not(i%23==0 and (y,m)==(2022,11)): continue
                    if rnd.random()<EMPTY: continue
                    sec=math.exp(lev)*(s+1e-3)*rnd.uniform(.3,2)*(1.6 if adopt and y==2024 and h in("vid.net","gam.co.uk") else 1)
                    day=rnd.choice([1,28]); u="chatgpt.com" if h=="openai.com" and rnd.random()<.5 else h
                    cat=sites[h][2] if h in sites else rnd.choice(["c1","c9",""])
                    V.append((i,f"{y}-{m:02d}-{day:02d} {rnd.choice(['00:00:00','23:59:59'])}",form(u),round(sec,3) if rnd.random()>.02 else 0,cat))
    rnd.shuffle(V)
    def put(f,h,rows):
        with open(os.path.join(D,f),"w",newline="") as g: w=csv.writer(g); w.writerow(h); w.writerows(rows)
    for k in range(3): put(f"visits/v{k}.csv",["machine_id","time","url","seconds","category"],V[k::3])
    put("demographics.csv",["machine_id","date","income","age_low","metro"],demo); put("machines.csv",["machine_id","work"],mach)
    put("site_labels.csv",["domain","label","exposed_activities"],[(d,a,b) for d,(a,b,_) in sites.items()])
    acs={(a,b):1+((a*5+b*3)%7) for a in range(1,9) for b in range(1,7)}; tot=sum(acs.values())
    put("acs_cells.csv",["income","age","share"],[(a,b,v/tot) for (a,b),v in acs.items()])
    def dom(u):
        h=u.lower().split("//")[-1].split("/")[0].split(":")[0]
        best=None
        for d in list(sites)+["chatgpt.com"]:
            if (h==d or h.endswith("."+d)) and (best is None or len(d)>len(best)): best=d
        return best or h
    W=[]
    for i,t,u,s,c in V:
        if s>0 and "2021"<=t[:4]<="2024": W.append((i,int(t[:4]),int(t[5:7]),t,dom(u),s,c or "none"))
    AG={18:1,30:2,65:6}
    def mine(S):
        mon=dd(set); early=dd(float); q=dd(float); pre=dd(float); use=set()
        for i,y,m,t,d,s,c in W:
            mon[i].add((y,m))
            if (2021,7)<=(y,m)<=(2022,6): early[i]+=s
            g=d in("openai.com","chatgpt.com")
            if g and t>="2022-11-30": use.add(i)
            k=sites[d][0] if d in sites else "none"
            if g and S["chatgpt_label"]=="productive": k="productive"
            q[i,y,(m-1)//3,k]+=s
            if g: q[i,y,(m-1)//3,"G"]+=s
            if y==2021: pre[i,d,c]+=s
        base=[]
        for i in sorted(mon):
            if i%41==0 or i%53==0 or i%59==0: continue
            a=len({x for x in mon[i] if x[0]==2021})>=6 and any(x>=(2022,12) for x in mon[i]); b=early[i]>=3600
            if {"text":a,"table":b,"both":a and b}[S["sample_rule"]]: base.append(i)
        n=dd(int)
        for i in base: n[inc[i],AG[ag[i]]]+=1
        num,den,mem=dd(float),dd(float),dd(dict)
        for (i,d,c),s in pre.items():
            if d in sites: h=float(sites[d][1]>=4); num[c]+=s*h; den[c]+=s; mem[c][d]=h
        cm={c:(num[c]/den[c] if S["category_mean"]=="time" else sum(mem[c].values())/len(mem[c])) for c in den}
        T0,E,L,B=dd(float),dd(float),dd(float),dd(float)
        for (i,d,c),s in pre.items():
            T0[i]+=s; E[i]+=s*(d in sites and sites[d][1]>=4); L[i]+=s*(d in sites); B[i]+=s*cm.get(c,0)
        K=("leisure","productive","mixed"); lg=(lambda v:math.log1p(v)) if S["zeros"]=="ln1p" else (lambda v:math.log(v) if v>0 else None)
        def cells(i,y):
            qs=[z for z in range(4) if any(q.get((i,y,z,k),0)>0 for k in K+("ad","none","G"))]
            if S["log_time"]=="q4": qs=[z for z in qs if z==3]
            o=[{k:q.get((i,y,z,k),0.) for k in K+("ad","none","G")} for z in qs]
            if S["log_time"]=="year_total" and o: o=[{k:sum(x[k] for x in o) for k in o[0]}]
            return o
        av=lambda x:(lambda z:sum(z)/len(z) if z else None)([v for v in x if v is not None])
        out={}
        for i in base:
            r={}
            for y in(2022,2024):
                o=cells(i,y); th=[sum(x[k] for k in K) for x in o]; al=[t+x["ad"]+x["none"] for t,x in zip(th,o)]
                r["all",y]=av([lg(v) for v in (al if S["all_sites"]=="all" else th)]); dn=th if S["share_total"]=="three" else al
                for k in K: r[k,y]=av([lg(x[k]) for x in o]); r["s"+k,y]=av([x[k]/v if v>0 else None for x,v in zip(o,dn)])
                r["G",y]=av([100*x["G"]/v if v>0 else None for x,v in zip(o,al)])
            ys=["all",*K,*("s"+k for k in K)]
            if any(r[a,y] is None for a in ys for y in(2022,2024)): continue
            ce=B[i]/T0[i] if T0[i] else None
            if S["category_form"]=="log" and ce is not None: ce=math.log(ce) if ce>0 else None
            out[i]=dict(use=float(i in use),G=r["G",2024],w=acs[inc[i],AG[ag[i]]]/tot/(n[inc[i],AG[ag[i]]]/len(base)) if S["weights"]=="acs" else 1.,
                z=math.log(E[i]/T0[i]) if T0[i] and E[i]>0 else None,ce=ce,ls=L[i]/T0[i] if T0[i] else None,cell=(inc[i],ag[i],me[i]),**{a:r[a,2024]-r[a,2022] for a in ys})
        ys=["all",*K,*("s"+k for k in K)]
        def reg(rows,y,x,z,ctl):
            cs=[r["cell"] for r in rows]; u=sorted(set(cs)); ix={c:j for j,c in enumerate(u)}
            F=np.zeros((len(rows),len(u))); F[range(len(rows)),[ix[c] for c in cs]]=1
            g=lambda k:np.array([r[k] for r in rows],float)[:,None]
            Cn=np.hstack([g(c) for c in ctl]+[F]); X=np.hstack([g(x),Cn]); Z=np.hstack([g(z),Cn]); w=g("w"); Y=g(y)
            A=Z.T@(w*X); pin=np.linalg.pinv(A); b=pin@(Z.T@(w*Y)); e=Y-X@b; M=np.zeros((Z.shape[1],)*2)
            for j in range(len(u)):
                m=F[:,j]==1; s=(Z[m]*(w*e)[m]).sum(0); M+=np.outer(s,s)
            N,G,k=len(rows),len(u),len(ctl)+2
            V=pin@M@pin.T*G/(G-1)*(N-1)/(N-k); return b[0,0],math.sqrt(V[0,0]),N
        def alone(rows):
            c=dd(int)
            for r in rows:c[r["cell"]]+=1
            return [r for r in rows if c[r["cell"]]>1] if S["singletons"]=="drop" else rows
        iv=alone([r for r in out.values() if None not in(r["z"],r["ce"],r["ls"])]); ol=alone(list(out.values())); res={}
        for c,y in enumerate(["use","G"]+ys[:4],1): res["V",c]=reg(iv,y,"z","z",["ce","ls"])
        for c,y in enumerate(ys,1): res["VI",c]=reg(iv,y,"use","z",["ce","ls"]); res["IA.2",c]=reg(ol,y,"use","use",[])
        return res,out
    bad=0
    sets=[{}]+[{k:o} for k,v in OPTIONS.items() for o in v if o!=DEFAULTS[k]]
    for s in sets:
        S={**DEFAULTS,**s}; name="_".join(f"{a}-{b}" for a,b in s.items()) or "default"
        t=run_all.run(D,f"{T}/{name}",f"{T}/{name}/out",[f"{a}={b}" for a,b in s.items()]).set_index(["table","column"])
        m,o=mine(S); h=pd.read_csv(f"{T}/{name}/households.csv").set_index("machine_id")
        same=set(h.index)==set(o)
        e=max(abs(t.loc[k,"estimate"]-v[0])/max(1e-6,abs(v[0])) for k,v in m.items()); se=max(abs(t.loc[k,"se"]/v[1]-1) for k,v in m.items()); n=all(t.loc[k,"n"]==v[2] for k,v in m.items())
        ok=same and e<1e-5 and se<1e-5 and n; bad+=not ok
        print("passed" if ok else "FAILED",PANEL,name)
    return bad


failed=panel("dense",20261223,1500,.55)+panel("sparse",99,4000,.86)
print("failed:",failed); sys.exit(failed>0)
