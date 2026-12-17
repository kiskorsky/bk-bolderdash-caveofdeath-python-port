import sys, os, random, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from emu import CPU, Halt
import cave_data
cave_data.load(os.environ.get('CAVE_BIN', 'Cave_Of_Dead.bin'))
from cave_core import Game, UP, DOWN, LEFT, RIGHT
JOY = {None:0, LEFT:0o100000, RIGHT:0o2000, UP:0o1000, DOWN:0o20000}   # overwritten from the image's own table in trial()
HEAD=0o7464

def run_to(c, targets, limit=3_000_000):
    n=0
    while n<limit:
        c.step(); n+=1
        if c.r[7] in targets: return c.r[7], n
    raise RuntimeError('limit')

def emu_state(c):
    m=c.m
    cells=list(m[0o3136:0o3136+256])
    ux,uy=m[0o7272],m[0o7273]
    cnt=c.rw(0o12716)
    mons=[]
    for i in range(cnt):
        xb,yb=m[0o37700+2*i],m[0o37700+2*i+1]
        def d(b): return {0:0,1:1,3:-1}[b>>6]
        x,y=xb&31,yb&31; dx,dy=d(xb),d(yb)
        moving=bool((x&1) or (y&1))
        ax,ay=(x-dx if x&1 else x)//2,(y-dy if y&1 else y)//2
        mons.append((ax,ay,dx,dy,moving))
    return dict(cells=cells,u=(ux,uy),score=c.rw(0o12700),lives=c.rw(0o4110),level=c.rw(0o4106),mons=mons,flag=c.rw(0o12162))

def my_state(g):
    return dict(cells=list(g.cells),u=g.player_units(),score=g.score,lives=g.lives,level=g.level,
                mons=[(m.x,m.y,m.dx,m.dy,m.moving) for m in g.monsters],flag=0 if g.roll_left_first else 0xffff)

from collections import deque
def bot(g, rnd):
    if g.pmoving: return None
    start=(g.px,g.py); prev={start:None}; dq=deque([start]); goal=None
    while dq:
        x,y=dq.popleft()
        if g.get(x,y) in (3,11) and (x,y)!=start: goal=(x,y); break
        for d in (UP,DOWN,LEFT,RIGHT):
            n=(x+d[0],y+d[1])
            if n in prev or not(0<=n[0]<16 and 0<=n[1]<16): continue
            if g.get(*n) in (0,1,3,11,2): prev[n]=((x,y),d); dq.append(n)
    if goal is None: return rnd.choice([UP,DOWN,LEFT,RIGHT])
    n=goal
    while prev[n][0]!=start: n=prev[n][0]
    return prev[n][1]

def trial(level, ticks, seed, verbose=False, usebot=False):
    rnd=random.Random(seed)
    c=CPU(); c.r[6]=0o774
    c.ww(0o4106,level); c.ww(0o4110,10); c.ww(0o12700,0)
    c.push(0o177776); c.r[7]=0o4112; run_to(c,{0o177776})
    c.r[7]=0o7276; run_to(c,{HEAD})
    tbl=[c.rw(0o2614+2*i) for i in range(4)]      # joystick bit masks differ between the two games
    JOY.update({LEFT:tbl[0],RIGHT:tbl[1],UP:tbl[2],DOWN:tbl[3]})
    g=Game(level)
    d=None; keep=0
    for t in range(ticks):
        if usebot and rnd.random()<0.9: d=bot(g,rnd)
        elif keep==0:
            d=rnd.choice([None,LEFT,RIGHT,UP,DOWN,UP,DOWN,LEFT,RIGHT]); keep=rnd.randint(1,8)
        keep-=1
        c.joy=JOY[d]
        try:
            pc,_=run_to(c,{HEAD,0o10456,0o12660})
        except Halt as e:
            return ('EMU-HALT',t,str(e))
        ev=g.tick(d)
        if pc==0o10456:
            return ('ok-died' if 'die' in ev else 'MISMATCH-death',t,ev)
        if pc==0o12660:
            return ('ok-complete' if 'level_complete' in ev else 'MISMATCH-complete',t,ev)
        a,b=emu_state(c),my_state(g)
        if 'die' in ev or 'level_complete' in ev:
            return ('MISMATCH-event',t,ev)
        if a!=b:
            diff=[k for k in a if a[k]!=b[k]]
            if verbose:
                print('tick',t,'dir',d,'diff',diff)
                for k in diff: print(k,'emu',a[k],'\n   me ',b[k])
            return ('MISMATCH',t,diff)
    return ('ok',ticks,None)

if __name__=='__main__':
    t0=time.time()
    levels=[int(x) for x in sys.argv[1].split(',')] if len(sys.argv)>1 else [0]
    ticks=int(sys.argv[2]) if len(sys.argv)>2 else 100
    seeds=int(sys.argv[3]) if len(sys.argv)>3 else 1
    for lv in levels:
        for s in range(seeds):
            print(lv,s,trial(lv,ticks,s,verbose=True,usebot=True), '%.1fs'%(time.time()-t0),flush=True)
