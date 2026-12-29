"""Bumps with spring washers (clamp left N), gap 0.40, measured stiffness. down = into the cap, up = into the V."""
import sys,pickle; from catch import *; import catch as K
W=pickle.load(open('wash.pkl','rb'))
for (age,N),c in W.items():
    for (k,d),v in c.items(): K.B[f'{age}{N:.0f}',k,d]=v
for (age,N) in W:
    a=f'{age}{N:.0f}'
    print(a,'| no catch 10 g %.2f |'%cycle(Crank(a),PERG*10)[0],'  '.join((lambda q,u:f'{g} g: down {q[0]:.2f}/{q[1].max():.0f} N, up {u[0]:.2f}/{u[1].max():.0f} N')(cycle(Crank(a,catches=(3.5,),travel=.40,kc=565.),PERG*g),cycle(Crank(a,catches=(3.5,),travel=.566,kc=9000.),PERG*g)) for g in(5,10,20,40)),flush=True)
