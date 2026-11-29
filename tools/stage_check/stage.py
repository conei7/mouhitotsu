# SurfaceMotor.cs と同じ手順でステージを解けるか確かめる。タイルは整数座標中心の1x1。
import math, sys
SKIN=0.02; PROBE=0.04; HALF=0.4; DT=0.02
# GameTuning と同じ値。高さ3マス・頂点まで0.36秒・歩きながらの距離6マス
JUMP_H=3.0; T_APEX=0.36; JUMP_D=6.0
GR=2*JUMP_H/(T_APEX*T_APEX); JUMP=2*JUMP_H/T_APEX; MOVE=JUMP_D/(2*T_APEX)
ZJUMP=9.0; MINV=3.0; BOOST=1.1; MAXFALL=24.0; CORNER=0.3
SPIKE_HALF=0.5
DIRV={'^':(0,1),'v':(0,-1),'<':(-1,0),'>':(1,0)}
def add(a,b): return (a[0]+b[0],a[1]+b[1])
def mul(a,s): return (a[0]*s,a[1]*s)
def dot(a,b): return a[0]*b[0]+a[1]*b[1]
def neg(a): return (-a[0],-a[1])
class World:
    def __init__(s,text):
        rows=text.rstrip('\n').split('\n'); s.H=len(rows); s.solid=set(); s.sw={}; s.spikes=set(); s.goal=None; s.start=None
        for r,line in enumerate(rows):
            for x,c in enumerate(line):
                y=s.H-1-r
                if c=='#': s.solid.add((x,y))
                elif c in DIRV: s.sw[(x,y)]=c
                elif c=='X': s.spikes.add((x,y))
                elif c=='G': s.goal=(x,y)
                elif c=='S': s.start=(x,y)
    def cast(s,o,d,dist):
        hs=HALF-SKIN; D=dist+SKIN; best=None
        ax=0 if d[0]!=0 else 1; pe=1-ax; sg=d[ax]; lead=o[ax]+sg*hs; trail=o[ax]-sg*hs
        for t in s.solid:
            if abs(o[pe]-t[pe])>=hs+0.5-1e-6: continue
            gap=(t[ax]-sg*0.5-lead)*sg; far=(t[ax]+sg*0.5-trail)*sg
            if far<=1e-6 or gap>D: continue
            g=max(gap,0.0)
            if best is None or g<best: best=g
        return None if best is None else (max(0.0,best-SKIN),neg(d))
class P:
    def __init__(s,w):
        s.w=w; s.pos=(float(w.start[0]),float(w.start[1])); s.gr=False; s.n=(0,1); s.v=(0.0,0.0)
        s.sec=[0.0,0.0]; s.on={}; s.cool={}; s.inside=set(); s.t=0.0; s.h=0; s.jq=None; s.dead=False; s.won=False; s.log=[]; s.coy=0; s.coyn=(0,1)
    def gravity(s):
        g=(s.sec[0]*GR,-GR+s.sec[1]*GR); return (0.0,0.0) if dot(g,g)<0.01 else g
    def st(s,n,g): return True if g==(0.0,0.0) else dot(g,n)<-0.01
    def sup(s,pos,n):
        r=s.w.cast(pos,neg(n),PROBE); return r is not None and dot(r[1],n)>0.5
    def launch(s,n,walk,diag,g):
        if g==(0.0,0.0): up=n; sp=ZJUMP
        else:
            m=math.hypot(*g); up=(-g[0]/m,-g[1]/m); sp=JUMP
        side=(up[1],-up[0])
        if diag and g==(0.0,0.0):
            v=add(up,mul(side,diag)); m=math.hypot(*v); v=mul(v,sp*BOOST/m)
        else: v=add(mul(up,sp),mul(side,walk))
        o=dot(v,n)
        if o<1.0: v=add(v,mul(n,1.0-o))
        return v
    def step(s):
        g=s.gravity(); walk=s.h*MOVE
        if s.gr: s.grounded(walk,g)
        else: s.air(walk,g)
        s.jq=None if s.jq is None else s.jq   # バッファは省略（1ステップだけ有効）
        s.jq=None; s.coy=max(0,s.coy-DT); s.t+=DT; s.triggers()
    def grounded(s,walk,g):
        n=s.n; t=(n[1],-n[0])
        if not s.st(n,g) or not s.sup(s.pos,n): s.gr=False; s.v=(0.0,0.0); s.log.append(('lost',round(s.t,2))); return
        if s.jq is not None:
            s.v=s.launch(n,walk,s.jq,g); s.gr=False; s.log.append(('jump',round(s.t,2),tuple(round(c,2) for c in s.pos))); return
        if walk==0: return
        d=mul(t,1 if walk>0 else -1); dist=abs(walk)*DT
        r=s.w.cast(s.pos,d,dist)
        if r:
            s.pos=add(s.pos,mul(d,r[0]))
            if s.st(r[1],g): s.n=r[1]
            return
        s.pos=add(s.pos,mul(d,dist))
        if s.sup(s.pos,n): return
        if s.st(d,g):
            probe=add(s.pos,mul(n,-(SKIN+0.03))); r=s.w.cast(probe,neg(d),dist+0.05)
            if r and dot(r[1],d)>0.5: s.pos=add(probe,mul(d,-r[0])); s.n=d; return
        s.gr=False; s.v=mul(d,abs(walk)); s.coy=0.1; s.coyn=n; s.log.append(('walkoff',round(s.t,2),tuple(round(c,2) for c in s.pos)))
    def air(s,walk,g):
        if s.jq is not None and s.coy>0: s.v=s.launch(s.coyn,walk,s.jq,g); s.coy=0
        if g==(0.0,0.0):
            sp=math.hypot(*s.v)
            if sp<0.05:
                for tw in [(0,-1),(0,1),(-1,0),(1,0)]:
                    if s.sup(s.pos,neg(tw)): s.land(neg(tw)); return
            elif sp<MINV: s.v=mul(s.v,MINV/sp)
        s.v=add(s.v,mul(g,DT))
        if g!=(0.0,0.0):
            m=math.hypot(*g); dn=(g[0]/m,g[1]/m); f=dot(s.v,dn)
            if f>MAXFALL: s.v=add(s.v,mul(dn,-(f-MAXFALL)))
        dl=mul(s.v,DT)
        if s.axis((dl[0],0.0),g): return
        s.axis((0.0,dl[1]),g)
    def axis(s,dl,g):
        dist=math.hypot(*dl)
        if dist<1e-6: return False
        d=(dl[0]/dist,dl[1]/dist); r=s.w.cast(s.pos,d,dist)
        if not r: s.pos=add(s.pos,dl); return False
        if s.st(r[1],g): s.pos=add(s.pos,mul(d,r[0])); s.land(r[1]); return True
        if s.corner(d,dist): return False
        s.pos=add(s.pos,mul(d,r[0]))
        # 重力と平行な面（ふつうの重力での壁）では横の速さを残す。壁を越えたらそのまま進む
        if dot(g,r[1])>0.01: s.v=add(s.v,mul(r[1],-dot(s.v,r[1])))
        return False
    def corner(s,d,dist):
        side=(d[1],-d[0]); off=0.1
        while off<=CORNER+1e-4:
            for sg in (-1,1):
                sh=mul(side,sg)
                if s.w.cast(s.pos,sh,off): continue
                c=add(s.pos,mul(sh,off))
                if s.w.cast(c,d,dist): continue
                s.pos=add(c,mul(d,dist)); return True
            off+=0.1
        return False
    def land(s,n): s.gr=True; s.n=n; s.v=(0.0,0.0); s.log.append(('land',round(s.t,2),n,tuple(round(c,2) for c in s.pos)))
    def touch(s,c): return abs(s.pos[0]-c[0])<HALF+0.5 and abs(s.pos[1]-c[1])<HALF+0.5
    def triggers(s):
        now={c for c in s.w.sw if s.touch(c)}
        for c in now-s.inside:
            if s.t-s.cool.get(c,-99)<1.0: continue
            s.cool[c]=s.t; v=DIRV[s.w.sw[c]]; k=-1 if s.on.get(c) else 1
            s.sec[0]+=k*v[0]; s.sec[1]+=k*v[1]; s.on[c]=not s.on.get(c,False)
            s.log.append(('switch',round(s.t,2),s.w.sw[c],s.on[c],tuple(s.sec)))
        s.inside=now
        if any(abs(s.pos[0]-c[0])<HALF+SPIKE_HALF and abs(s.pos[1]-c[1])<HALF+SPIKE_HALF for c in s.w.spikes): s.dead=True
        if s.w.goal and s.touch(s.w.goal): s.won=True
def solve(name,text,plan,maxt=30,verbose=False):
    """plan: [(条件 lambda p, 動作)] を順に1回ずつ実行。動作は ('h',±1/0) / ('jump',diag)"""
    w=World(text); p=P(w); i=0
    while p.t<maxt and not p.dead and not p.won:
        while i<len(plan) and plan[i][0](p):
            k,v=plan[i][1]; i+=1
            if k=='h': p.h=v
            else: p.jq=v
        p.step()
    res='CLEAR' if p.won else ('DEAD' if p.dead else 'TIMEOUT')
    print('%-34s %s t=%.2f pos=(%.2f,%.2f) steps=%d/%d'%(name,res,p.t,p.pos[0],p.pos[1],i,len(plan)))
    if verbose or res!='CLEAR':
        for l in p.log[-12:]: print('    ',l)
    return res
