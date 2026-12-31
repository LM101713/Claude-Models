"""Quick 2D look: silhouettes of a part's layers at given heights (matplotlib)."""
import sys, trimesh, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
D="models/stl/"
fig,ax=plt.subplots(1,3,figsize=(21,10))
def draw(a,f,z,c):
    m=trimesh.load(D+f); s=m.section(plane_origin=[0,0,z],plane_normal=[0,0,1])
    p,T=s.to_2D()
    for g in p.polygons_full:
        g=__import__("shapely.affinity",fromlist=["x"]).affine_transform(g,[T[0,0],T[0,1],T[1,0],T[1,1],T[0,3],T[1,3]])
        xs,ys=g.exterior.xy
        from matplotlib.path import Path; from matplotlib.patches import PathPatch
        import numpy as np
        v=[];k=[]
        for r in [g.exterior,*g.interiors]:
            q=np.array(r.coords); v+=list(q); k+=[Path.MOVETO]+[Path.LINETO]*(len(q)-2)+[Path.CLOSEPOLY]
        a.add_patch(PathPatch(Path(v,k),fc=c,ec="none"))
draw(ax[0],"01_fascia_GREEN.stl",3,"#0f6b45");draw(ax[0],"01_fascia_GOLD.stl",5.6,"#d9a52c");draw(ax[0],"02_dial_CREAM.stl",1.5,"#f3ead0");draw(ax[0],"02_dial_BLACK.stl",3.3,"k")
draw(ax[0],"03_bezel_GOLD.stl",1,"#d9a52c");draw(ax[0],"13_hour_hand_5.2_BLACK.stl",.8,"#444")
draw(ax[1],"04_shell_GREEN.stl",20,"#0f6b45");draw(ax[1],"05_back_cover_GREEN.stl",7,"r")
draw(ax[2],"04_shell_GREEN.stl",39,"#0f6b45");draw(ax[2],"05_back_cover_GREEN.stl",1.8,"#8c8")
for a in ax: a.set_aspect("equal"); a.set_xlim(-75,75); a.set_ylim(-85,125)
plt.tight_layout(); plt.savefig(sys.argv[1],dpi=80)
