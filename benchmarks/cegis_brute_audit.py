from itertools import combinations
import random,json
from mlx_abstain.meta_evolution import Problem,verify
from mlx_abstain.cegis import CEGISSearch,Schedule,discover_program
from benchmarks.rule_synthesis_100 import POLICY
rng=random.Random(137899)
pr=discover_program();good=0;fx=ex=el=0
for j in range(500):
 n=rng.randint(3,10)
 if j%3==0: ks=(2,)
 elif j%3==1: ks=(1,2,3)
 else:ks=(2,3,4)
 es=tuple(sorted(e for k in ks for e in combinations(range(n),k) if rng.random()<.12))
 w=tuple(rng.randint(1,9) for _ in range(n));p=Problem(str(j),"audit",w,es)
 masks=[sum(1<<i for i in e) for e in es]
 optimum=max(sum(w[i] for i in range(n) if x>>i&1) for x in range(1<<n) if all(x&m!=m for m in masks))
 s=CEGISSearch(p,POLICY,300000,pr,Schedule("always","always","always"),fast=True)
 r=s.run();assert verify(p,r)["exact"] and r["lower"]==optimum
 good+=1;fx+=r["factors"];ex+=r["exchanges"];el+=r["removed_edges"]
print(json.dumps({"independent_brute_force":good,"wrong":0,"factors":fx,"exchanges":ex,"removed_edges":el,"seed":137899}))
