# SurfaceMotor.cs と同じ手順でステージを解けるか確かめる。タイルは整数座標中心の1x1。
# 箱（SlidingBody.cs）、ボタン（WallButton.cs）、切り替え壁（ToggleableWall*.cs）も同じ決まりで動かす。
# 一方通行の足場（T U [ ]）は OneWay.cs と同じ決まり。立てる面へ外側から向かう動きだけを止める。
import math, sys
SKIN=0.02; PROBE=0.04; HALF=0.4; DT=0.02
# GameTuning と同じ値。高さ3マス・頂点まで0.36秒・歩きながらの距離6マス
JUMP_H=3.3; T_APEX=0.36; JUMP_D=6.3
GR=2*JUMP_H/(T_APEX*T_APEX); JUMP=2*JUMP_H/T_APEX; MOVE=JUMP_D/(2*T_APEX)
ZJUMP=9.0; MINV=3.0; BOOST=1.1; MAXFALL=24.0; CORNER=0.3
SPIKE_HALF=0.5
LIP_DEATH=True     # 足場が全部トゲにおおわれた面ならやられる（P.on_covered）。2026-12-13 に足した
LIP_EDGE=0.03      # 足場と体の重なりがこれより狭いマスは、足場に数えない
FALL_HALF=0.5       # 落下（_）の当たり判定（FallZone.prefab のコライダー 1）。トゲと同じく触れたら終わり
REGRAB_TRAVEL=0.005; REGRAB_TICKS=3   # SurfaceMotor.RegrabTravel / RegrabTicks
NUDGE_TICKS=3       # 角をよけた後、よけ返さないコマ数（SurfaceMotor.NudgeTicks）。2026-12-24 に足した
SLOW=0.25           # Shift を押している間の歩く速さの倍率（GameTuning.slowMultiplier）
BOX_HALF=0.5        # 箱は1マスちょうど
BTN_HALF=0.4        # ボタンの当たり判定（WallButton.prefab のコライダー 0.8）
SW_BOX_HALF=0.45    # 重力スイッチの当たり判定（プレハブの大きさ 0.9）。プレイヤーも箱もこの大きさで触れる
WALL_CHECK_HALF=0.45  # 切り替え壁が閉まるとき、中に誰かいるかを調べる大きさ
COOLDOWN=1.0        # 重力スイッチを続けて踏めるまでの秒数
BTN_COOLDOWN=0.5    # ボタンは 0.5 秒（WallButton.prefab の値）
GRAVITY_PAUSE=0.1   # 重力が変わるとプレイヤーだけ少し止まる（GameTuning.gravityChangePause）。箱は止まらない
DIRV={'^':(0,1),'v':(0,-1),'<':(-1,0),'>':(1,0)}
ONEWAY={'T':(0,1),'U':(0,-1),'[':(-1,0),']':(1,0)}   # 一方通行の足場。値は立てる面の向き（世界で決まっていて、重力で変わらない）
ONEWAY_TOL=0.005    # OneWay.Tolerance。面の内側へこれより深く入っていたら、もう外側とは数えない
def add(a,b): return (a[0]+b[0],a[1]+b[1])
def mul(a,s): return (a[0]*s,a[1]*s)
def dot(a,b): return a[0]*b[0]+a[1]*b[1]
def neg(a): return (-a[0],-a[1])

def rect_gap(o,d,dist,hs,rects):
    """半分の大きさ hs の箱を o から d へ dist 動かすとき、rects（中心x, 中心y, 半分の大きさ）に当たるまでの隙間。当たらなければ None"""
    D=dist+SKIN; best=None
    ax=0 if d[0]!=0 else 1; pe=1-ax; sg=d[ax]; lead=o[ax]+sg*hs; trail=o[ax]-sg*hs
    for c in rects:
        hr=c[2]
        if abs(o[pe]-c[pe])>=hs+hr-1e-6: continue
        gap=(c[ax]-sg*hr-lead)*sg; far=(c[ax]+sg*hr-trail)*sg
        if far<=1e-6 or gap>D: continue
        if gap<-1e-9:
            # すでに重なっている（1コマ遅れで起きる）。Unity の BoxCast は距離0と「いちばん浅く重なっている向き」の法線を返す。
            # その向きへ押し込む動きだけが止まり、ほかの向きへは動ける（実機で確かめた）
            oa=hs+hr-abs(o[ax]-c[ax]); op=hs+hr-abs(o[pe]-c[pe])
            if oa>op or (o[ax]-c[ax])*sg>=0: continue
            gap=0.0
        g=max(gap,0.0)
        if best is None or g<best: best=g
    return best

class World:
    def __init__(s,text):
        rows=text.rstrip('\n').split('\n'); s.H=len(rows); s.solid=set(); s.sw={}; s.spikes=set(); s.falls=set(); s.goal=None; s.start=None
        s.boxes=[]; s.buttons={}; s.toggle={}; s.oneway={}
        for r,line in enumerate(rows):
            for x,c in enumerate(line):
                y=s.H-1-r
                if c in '#=': s.solid.add((x,y))   # = は関所。閉じているときは壁
                elif c in DIRV: s.sw[(x,y)]=c
                elif c in ONEWAY: s.oneway[(x,y)]=ONEWAY[c]
                elif c=='X': s.spikes.add((x,y))
                elif c=='_': s.falls.add((x,y))
                elif c=='G': s.goal=(x,y)
                elif c=='S': s.start=(x,y)
                elif c=='B': s.boxes.append((float(x),float(y)))
                elif '0'<=c<='9': s.buttons[(x,y)]=ord(c)-ord('0')
                elif 'a'<=c<='j': s.toggle[(x,y)]=(ord(c)-ord('a'),True)     # 初めは閉じている壁
                elif 'k'<=c<='t': s.toggle[(x,y)]=(ord(c)-ord('k'),False)    # 初めは開いている壁
        s.groups=sorted(set(s.toggle.values()))
    def gap(s,o,d,dist,hs):
        """動かない壁だけを相手にした隙間。近くのマスだけ見る"""
        D=dist+SKIN; best=None
        ax=0 if d[0]!=0 else 1; pe=1-ax; sg=d[ax]; lead=o[ax]+sg*hs; trail=o[ax]-sg*hs
        a0=min(trail,lead+sg*D); a1=max(trail,lead+sg*D)
        for ta in range(int(math.floor(a0-0.5)),int(math.ceil(a1+0.5))+1):
            for tp in range(int(math.floor(o[pe]-hs-0.5)),int(math.ceil(o[pe]+hs+0.5))+1):
                t=(ta,tp) if ax==0 else (tp,ta)
                if t not in s.solid:
                    f=s.oneway.get(t)
                    if f is None: continue
                    # 一方通行の足場: 立てる面へ向かい、箱のふちがまだ面の外側にあるときだけ当たる（OneWay.Blocks）
                    if dot(d,f)>-0.5 or dot(o,f)-hs<dot(t,f)+0.5-ONEWAY_TOL: continue
                if abs(o[pe]-t[pe])>=hs+0.5-1e-6: continue
                gap=(t[ax]-sg*0.5-lead)*sg; far=(t[ax]+sg*0.5-trail)*sg
                if far<=1e-6 or gap>D: continue
                g=max(gap,0.0)
                if best is None or g<best: best=g
        return best
    def cast(s,o,d,dist):
        best=s.gap(o,d,dist,HALF-SKIN)
        return None if best is None else (max(0.0,best-SKIN),neg(d))

class P:
    def __init__(s,w):
        s.w=w; s.pos=(float(w.start[0]),float(w.start[1])); s.gr=False; s.n=(0,1); s.v=(0.0,0.0)
        s.sec=[0.0,0.0]; s.on={}; s.cool={}; s.inside=set(); s.t=0.0; s.h=0; s.jq=None; s.dead=False; s.won=False; s.log=[]; s.coy=0; s.coyn=(0,1)
        s.leftn=(0,1); s.leftt=0   # 離れたばかりの面とその残りコマ（SurfaceMotor.leftNormal / leftTicks）
        s.nudge=(0,0); s.nudt=0    # 角をよけてずらした向きとその残りコマ（SurfaceMotor.AirMemory）
        s.boxes=list(w.boxes); s.bv=[(0.0,0.0)]*len(w.boxes); s.binside=set()
        s.tog={}          # チャンネル → 切り替わっているか
        s.pend=set()      # 閉まりたいが、中に誰かいて待っている壁のマス
        s.dyn=[]          # このコマでプレイヤーが当たる動く相手（閉じている切り替え壁と箱）
        s.moving=False    # 箱が動いているか
        s.lastg=None; s.pause=0.0
    def gravity(s):
        g=(s.sec[0]*GR,-GR+s.sec[1]*GR); return (0.0,0.0) if dot(g,g)<0.01 else g
    def st(s,n,g): return True if g==(0.0,0.0) else dot(g,n)<-0.01
    def cast(s,o,d,dist):
        """プレイヤーの当たり。壁に加えて、閉じている切り替え壁と箱にも当たる"""
        r=s.w.cast(o,d,dist)
        if not s.dyn: return r
        g=rect_gap(o,d,dist,HALF-SKIN,s.dyn)
        if g is None: return r
        t=max(0.0,g-SKIN)
        return (t,neg(d)) if r is None or t<r[0] else r
    def on_covered(s):
        """立っている足場が、全部トゲにおおわれた面だけか。トゲの下の床の角に乗ると、体がトゲのマスに入るのに当たらない（2026-12-13、3-5）。
        CharacterBase.StandingOnSpikes と同じ。足の先のマスの列のうち、体と重なる壁（閉じた切り替え壁も）を見る。箱が1つでもあれば立てる"""
        if not s.gr: return False
        n=(int(round(s.n[0])),int(round(s.n[1]))); tg=(n[1],-n[0])
        d=round(s.pos[0]*n[0]+s.pos[1]*n[1]-HALF-0.5)
        along=s.pos[0]*tg[0]+s.pos[1]*tg[1]
        lo,hi=along-HALF+LIP_EDGE,along+HALF-LIP_EDGE
        closed={(r[0],r[1]) for r in s.wall_rects()}
        boxes={(round(b[0]),round(b[1])) for b in s.boxes}
        found=False
        for k in range(math.floor(lo+0.5),math.floor(hi+0.5)+1):
            if k+0.5<=lo or k-0.5>=hi: continue
            c=(n[0]*d+tg[0]*k,n[1]*d+tg[1]*k)
            if c in boxes: return False
            if c in s.w.solid or c in closed:
                if (c[0]+n[0],c[1]+n[1]) not in s.w.spikes: return False
                found=True
        return found
    def sup(s,pos,n):
        r=s.cast(pos,neg(n),PROBE); return r is not None and dot(r[1],n)>0.5
    def launch(s,n,walk,diag,g):
        # 重力があるときの Q / E は、その向きへ歩きながら跳ぶのと同じ（SurfaceMotor.Jump, 2026-12-06）。search.py の jumpwalk と同じ手
        # Shift を押していればゆっくり歩きながら跳ぶのと同じ（2026-12-18）
        # 無重力でも Shift を押していれば同じ（2026-12-26）
        slow=getattr(s,'slow',False)
        if diag and (g!=(0.0,0.0) or slow): walk=MOVE*(SLOW if slow else 1.0)*(1 if diag>0 else -1); diag=0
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
    # ---------------------------------------------------------------- 切り替え壁
    def wall_rects(s):
        if not s.w.toggle: return []
        return [(c[0],c[1],0.5) for c,(ch,init) in s.w.toggle.items() if init!=s.tog.get(ch,False) and c not in s.pend]
    def occupied(s,c):
        """その壁のマスの中に、プレイヤーか箱がいるか"""
        if abs(s.pos[0]-c[0])<HALF+WALL_CHECK_HALF and abs(s.pos[1]-c[1])<HALF+WALL_CHECK_HALF: return True
        for b in s.boxes:
            if abs(b[0]-c[0])<BOX_HALF+WALL_CHECK_HALF and abs(b[1]-c[1])<BOX_HALF+WALL_CHECK_HALF: return True
        return False
    def press(s,ch):
        s.tog[ch]=not s.tog.get(ch,False)
        for c,(wch,init) in s.w.toggle.items():
            if wch!=ch: continue
            if init!=s.tog[ch]:           # これから閉まる。中に誰かいたら、出るまで待つ
                if s.occupied(c): s.pend.add(c)
            else: s.pend.discard(c)
        s.log.append(('button',round(s.t,2),ch,s.tog[ch]))
    # ---------------------------------------------------------------- 箱
    def box_step(s,i,g,others):
        pos=s.boxes[i]; v=add(s.bv[i],mul(g,DT))
        if g!=(0.0,0.0):
            m=math.hypot(*g); dn=(g[0]/m,g[1]/m); f=dot(v,dn)
            if f>MAXFALL: v=add(v,mul(dn,-(f-MAXFALL)))
        hs=BOX_HALF-SKIN
        for ax in (0,1):
            dl=v[ax]*DT; dist=abs(dl)
            if dist<1e-6: continue
            d=((1.0 if dl>0 else -1.0),0.0) if ax==0 else (0.0,(1.0 if dl>0 else -1.0))
            a=s.w.gap(pos,d,dist,hs); b=rect_gap(pos,d,dist,hs,others)
            gp=a if b is None else (b if a is None else min(a,b))
            if gp is None: pos=add(pos,mul(d,dist)); continue
            pos=add(pos,mul(d,max(0.0,gp-SKIN)))
            v=(0.0,v[1]) if ax==0 else (v[0],0.0)
        moved=abs(pos[0]-s.boxes[i][0])+abs(pos[1]-s.boxes[i][1])>1e-5
        s.boxes[i]=pos; s.bv[i]=v
        return moved
    # ---------------------------------------------------------------- 1コマ
    def step(s):
        g=s.gravity(); walk=s.h*MOVE*(SLOW if getattr(s,'slow',False) else 1.0)
        if s.boxes or s.w.toggle:
            # Unity では当たり判定の位置が1コマ遅れて更新される。箱もプレイヤーも、相手の前のコマの位置を見る
            tiles=s.wall_rects(); snap=list(s.boxes); me=(s.pos[0],s.pos[1],HALF); s.moving=False
            for i in range(len(s.boxes)):
                others=tiles+[(b[0],b[1],BOX_HALF) for j,b in enumerate(snap) if j!=i]+[me]
                if s.box_step(i,g,others): s.moving=True
            s.dyn=tiles+[(b[0],b[1],BOX_HALF) for b in snap]
        if s.lastg is not None and g!=s.lastg: s.pause=GRAVITY_PAUSE
        s.lastg=g
        if s.pause>1e-9:
            # 止まっている間に押したジャンプは、動き出したときに出る
            s.pause-=DT; s.t+=DT; s.triggers(); return
        if s.gr: s.grounded(walk,g)
        else: s.air(walk,g)
        s.jq=None; s.coy=max(0,s.coy-DT); s.leftt=max(0,s.leftt-1); s.nudt=max(0,s.nudt-1); s.t+=DT; s.triggers()
    def grounded(s,walk,g):
        n=s.n; t=(n[1],-n[0])
        if not s.st(n,g) or not s.sup(s.pos,n): s.gr=False; s.v=(0.0,0.0); s.leftn=n; s.leftt=REGRAB_TICKS+1; s.log.append(('lost',round(s.t,2))); return
        if s.jq is not None:
            s.v=s.launch(n,walk,s.jq,g); s.gr=False; s.log.append(('jump',round(s.t,2),tuple(round(c,2) for c in s.pos))); return
        if walk==0: return
        d=mul(t,1 if walk>0 else -1); dist=abs(walk)*DT
        r=s.cast(s.pos,d,dist)
        if r:
            s.pos=add(s.pos,mul(d,r[0]))
            if s.st(r[1],g): s.n=r[1]
            return
        start=s.pos
        s.pos=add(s.pos,mul(d,dist))
        if s.sup(s.pos,n): return
        # 外側の角で側面が立てる面なら回り込む。無重力では回り込まず、歩いた勢いのまま放り出す（2026-12-03）
        if g!=(0.0,0.0) and s.st(d,g):
            probe=add(s.pos,mul(n,-(SKIN+0.03))); r=s.cast(probe,neg(d),dist+0.05)
            if r and dot(r[1],d)>0.5: s.pos=add(probe,mul(d,-r[0])); s.n=d; return
        # 離れるのは足場の端ちょうど。コマの残りは捨て、次のコマから落ちる。どこから歩いても同じ所に着地する
        s.pos=add(start,mul(d,s.edge(start,d,dist,n)))
        s.gr=False; s.v=mul(d,abs(walk)); s.coy=0.1; s.coyn=n; s.leftn=n; s.leftt=REGRAB_TICKS+1; s.log.append(('walkoff',round(s.t,2),tuple(round(c,2) for c in s.pos)))
    def edge(s,start,d,dist,n):
        """start から d へ進んで、足場の支えが切れるまでの距離。SurfaceMotor.EdgeDistance と同じ二分探索"""
        lo=0.0; hi=dist
        for _ in range(16):
            m=(lo+hi)*0.5
            if s.sup(add(start,mul(d,m)),n): lo=m
            else: hi=m
        return hi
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
        d=(dl[0]/dist,dl[1]/dist); r=s.cast(s.pos,d,dist)
        if not r: s.pos=add(s.pos,dl); return False
        # 離れたばかりの面に動かないまま当たっても降りない（SurfaceMotor.MoveAxis の regrab）。実機は角を太く見るので起きる。計算では起きない
        regrab=s.leftt>0 and r[0]<REGRAB_TRAVEL and dot(r[1],s.leftn)>0.5
        if s.st(r[1],g) and not regrab: s.pos=add(s.pos,mul(d,r[0])); s.land(r[1]); return True
        if regrab: s.pos=add(s.pos,mul(d,r[0])); return False
        # よけたばかりの角へ戻る向きの動きでは、ずらさない。縦と横のよけが引っぱり合って震えるのを防ぐ（SurfaceMotor.MoveAxis）
        if s.nudt>0 and dot(d,s.nudge)<-0.5: s.nudt=NUDGE_TICKS+1
        elif s.corner(d,dist): return False
        s.pos=add(s.pos,mul(d,r[0]))
        # 重力と平行な面（ふつうの重力での壁）は、上がっている間だけ横の速さを残す。段を越えたらそのまま進む
        # 落ちている間に壁へ当たったら、横の速さを消す
        aw=dot(g,r[1])
        if aw>0.01 or (abs(aw)<=0.01 and dot(s.v,g)>0): s.v=add(s.v,mul(r[1],-dot(s.v,r[1])))
        return False
    def corner(s,d,dist):
        side=(d[1],-d[0]); off=0.1
        while off<=CORNER+1e-4:
            for sg in (-1,1):
                sh=mul(side,sg)
                if s.cast(s.pos,sh,off): continue
                c=add(s.pos,mul(sh,off))
                if s.cast(c,d,dist): continue
                s.pos=add(c,mul(d,dist)); s.nudge=sh; s.nudt=NUDGE_TICKS+1; return True
            off+=0.1
        return False
    def land(s,n): s.gr=True; s.n=n; s.v=(0.0,0.0); s.log.append(('land',round(s.t,2),n,tuple(round(c,2) for c in s.pos)))
    def touch(s,c): return abs(s.pos[0]-c[0])<HALF+0.5 and abs(s.pos[1]-c[1])<HALF+0.5
    def flip(s,c,who):
        """重力スイッチを切り替える。待ち時間はプレイヤーが続けて踏んだときだけ。箱は通るたびに必ず切り替える"""
        if who=='player':
            if s.t-s.cool.get(c,-99)<COOLDOWN: return
            s.cool[c]=s.t
        v=DIRV[s.w.sw[c]]; k=-1 if s.on.get(c) else 1
        s.sec[0]+=k*v[0]; s.sec[1]+=k*v[1]; s.on[c]=not s.on.get(c,False)
        s.log.append(('switch',round(s.t,2),s.w.sw[c],s.on[c],tuple(s.sec),who))
    def push(s,c,who):
        if who=='player':
            if s.t-s.cool.get(c,-99)<BTN_COOLDOWN: return
            s.cool[c]=s.t
        s.press(s.w.buttons[c])
    def triggers(s):
        now={c for c in s.w.sw if abs(s.pos[0]-c[0])<HALF+SW_BOX_HALF and abs(s.pos[1]-c[1])<HALF+SW_BOX_HALF}
        if s.w.buttons:
            now|={c for c in s.w.buttons if abs(s.pos[0]-c[0])<HALF+BTN_HALF and abs(s.pos[1]-c[1])<HALF+BTN_HALF}
        for c in now-s.inside:
            if c in s.w.sw: s.flip(c,'player')
            else: s.push(c,'player')
        s.inside=now
        if s.boxes:
            bnow=set()
            for i,b in enumerate(s.boxes):
                for c in s.w.sw:
                    if abs(b[0]-c[0])<BOX_HALF+SW_BOX_HALF and abs(b[1]-c[1])<BOX_HALF+SW_BOX_HALF: bnow.add((i,c))
                for c in s.w.buttons:
                    if abs(b[0]-c[0])<BOX_HALF+BTN_HALF and abs(b[1]-c[1])<BOX_HALF+BTN_HALF: bnow.add((i,c))
            for (i,c) in sorted(bnow-s.binside):
                if c in s.w.sw: s.flip(c,'box')
                else: s.push(c,'box')
            s.binside=bnow
        if s.pend:
            for c in list(s.pend):
                if not s.occupied(c): s.pend.discard(c)
        if any(abs(s.pos[0]-c[0])<HALF+SPIKE_HALF and abs(s.pos[1]-c[1])<HALF+SPIKE_HALF for c in s.w.spikes): s.dead=True
        if LIP_DEATH and s.w.spikes and s.on_covered(): s.dead=True
        if any(abs(s.pos[0]-c[0])<HALF+FALL_HALF and abs(s.pos[1]-c[1])<HALF+FALL_HALF for c in s.w.falls): s.dead=True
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
