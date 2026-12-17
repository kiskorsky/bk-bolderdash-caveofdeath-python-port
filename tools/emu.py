"""Minimal PDP-11 emulator, just enough to run Cave of Death headless (ground truth for the port)."""
import struct
class Halt(Exception): pass
class CPU:
    def __init__(s, path=__import__('os').environ.get('CAVE_BIN','Cave_Of_Dead.bin')):
        d=open(path,'rb').read(); base=struct.unpack('<H',d[:2])[0]
        s.m=bytearray(65536); s.m[base:base+len(d)-4]=d[4:]
        if base==0o1000 and d[4:8]==struct.pack('<HH',0o137,0o37664): s.m[0o720:0o720+(0o37664-0o1004)]=s.m[0o1004:0o37664]
        s.r=[0]*8; s.N=s.Z=s.V=s.C=0; s.joy=0; s.keyflag=0o100
    # --- memory
    def rb(s,a):
        a&=0xffff
        if a==0o177716 or a==0o177717: return s.keyflag if a==0o177716 else 0
        if a==0o177714: return s.joy&255
        if a==0o177715: return s.joy>>8
        return s.m[a]
    def rw(s,a):
        a&=0xffff
        if a>=0o160000:
            if a==0o177714: return s.joy
            if a==0o177716: return s.keyflag
            return 0
        return s.m[a]|(s.m[a+1]<<8)
    def wb(s,a,v):
        a&=0xffff
        if a<0o160000: s.m[a]=v&255
    def ww(s,a,v):
        a&=0xffff
        if a<0o160000: s.m[a]=v&255; s.m[a+1]=(v>>8)&255
    # --- operands
    def ea(s,mode,reg,byte):
        r=s.r; inc=2 if (reg>=6 or not byte) else 1
        if mode==0: return ('r',reg)
        if mode==1: return ('m',r[reg])
        if mode==2: a=r[reg]; r[reg]=(a+inc)&0xffff; return ('m',a)
        if mode==3: a=r[reg]; r[reg]=(a+2)&0xffff; return ('m',s.rw(a))
        if mode==4: r[reg]=(r[reg]-inc)&0xffff; return ('m',r[reg])
        if mode==5: r[reg]=(r[reg]-2)&0xffff; return ('m',s.rw(r[reg]))
        x=s.rw(r[7]); r[7]=(r[7]+2)&0xffff
        if mode==6: return ('m',(r[reg]+x)&0xffff)
        return ('m',s.rw((r[reg]+x)&0xffff))
    def rd(s,loc,byte):
        k,a=loc
        if k=='r': return s.r[a]&(255 if byte else 0xffff)
        return s.rb(a) if byte else s.rw(a)
    def wr(s,loc,v,byte,sx=False):
        k,a=loc
        if k=='r':
            if byte: s.r[a]=(s.r[a]&0xff00|(v&255)) if not sx else ((v&255)|(0xff00 if v&128 else 0))
            else: s.r[a]=v&0xffff
        elif byte: s.wb(a,v)
        else: s.ww(a,v)
    def nz(s,v,byte):
        m=0x80 if byte else 0x8000; v&=(0xff if byte else 0xffff)
        s.N=1 if v&m else 0; s.Z=1 if v==0 else 0
    def push(s,v): s.r[6]=(s.r[6]-2)&0xffff; s.ww(s.r[6],v)
    def pop(s): v=s.rw(s.r[6]); s.r[6]=(s.r[6]+2)&0xffff; return v
    def step(s):
        r=s.r; pc=r[7]; i=s.rw(pc); r[7]=(pc+2)&0xffff
        b=(i>>15)&1; op=(i>>12)&7
        if op in (1,2,3,4,5,6) or (b and op in(1,2,3,4,5,6)) or (op==6 and b):
            pass
        top=i>>12
        if top in (1,2,3,4,5,6,9,10,11,12,13,14):
            byte=9<=top<=13; base=top&7
            if top==14: base=7  # SUB (word)
            sm,sr,dm,dr=(i>>9)&7,(i>>6)&7,(i>>3)&7,i&7
            M=0xff if byte else 0xffff; SB=0x80 if byte else 0x8000
            sl=s.ea(sm,sr,byte); sv=s.rd(sl,byte)
            if base==1: # MOV
                dl=s.ea(dm,dr,byte); s.wr(dl,sv,byte,sx=True); s.nz(sv,byte); s.V=0; return
            dl=s.ea(dm,dr,byte); dv=s.rd(dl,byte)
            if base==2:
                t=(sv-dv)&M; s.nz(t,byte); s.C=1 if sv<dv else 0
                s.V=1 if ((sv^dv)&(sv^t)&SB) else 0; return
            if base==3: s.nz(sv&dv,byte); s.V=0; return
            if base==4: t=dv&~sv&M; s.wr(dl,t,byte); s.nz(t,byte); s.V=0; return
            if base==5: t=(dv|sv)&M; s.wr(dl,t,byte); s.nz(t,byte); s.V=0; return
            if base==6: # ADD / SUB
                if top==6:
                    t=sv+dv; s.C=1 if t>M else 0; t&=M
                    s.V=1 if (~(sv^dv)&(sv^t)&SB) else 0
                else:
                    t=(dv-sv); s.C=1 if dv<sv else 0; t&=M
                    s.V=1 if ((sv^dv)&(dv^t)&SB) else 0
                s.wr(dl,t,byte); s.nz(t,byte); return
            if base==7: # SUB (top==14)
                t=(dv-sv); s.C=1 if dv<sv else 0; t&=M
                s.V=1 if ((sv^dv)&(dv^t)&SB) else 0
                s.wr(dl,t,byte); s.nz(t,byte); return
        if (i>>9)==0o77: # SOB
            reg=(i>>6)&7; r[reg]=(r[reg]-1)&0xffff
            if r[reg]: r[7]=(r[7]-2*(i&63))&0xffff
            return
        if (i>>9)==0o04: # JSR
            reg=(i>>6)&7; l=s.ea((i>>3)&7,i&7,0); a=l[1]
            s.push(r[reg]); r[reg]=r[7]; r[7]=a; return
        if (i>>3)==0o20: # RTS
            reg=i&7; r[7]=r[reg]; r[reg]=s.pop(); return
        if (i>>9) in (0o70,0o71,0o72,0o73,0o74):
            raise Halt('unimpl %o at %o'%(i,pc))
        # branches
        hi=i&0o177400
        br={0o000400:lambda:1,0o001000:lambda:not s.Z,0o001400:lambda:s.Z,0o002000:lambda:not(s.N^s.V),0o002400:lambda:s.N^s.V,
            0o003000:lambda:not(s.Z or (s.N^s.V)),0o003400:lambda:s.Z or (s.N^s.V),0o100000:lambda:not s.N,0o100400:lambda:s.N,
            0o101000:lambda:not(s.C or s.Z),0o101400:lambda:s.C or s.Z,0o102000:lambda:not s.V,0o102400:lambda:s.V,
            0o103000:lambda:not s.C,0o103400:lambda:s.C}
        if hi in br:
            if br[hi](): o=i&255; o=o-256 if o&128 else o; r[7]=(r[7]+2*o)&0xffff
            return
        if i&0o177700 in (0o000100,):  # JMP
            l=s.ea((i>>3)&7,i&7,0); r[7]=l[1]; return
        c=(i>>6)&0o777; byte=(i>>15)&1
        M=0xff if byte else 0xffff; SB=0x80 if byte else 0x8000
        one=(0o003,0o050,0o051,0o052,0o053,0o054,0o055,0o056,0o057,0o060,0o061,0o062,0o063,0o067)
        if c in one and not(c in(0o003,0o067) and byte):
            l=s.ea((i>>3)&7,i&7,byte); v=s.rd(l,byte)
            if c==0o003: t=((v<<8)|(v>>8))&0xffff; s.wr(l,t,0); s.N=1 if t&0x80 else 0; s.Z=1 if (t&255)==0 else 0; s.V=s.C=0; return
            if c==0o050: s.wr(l,0,byte); s.N=0;s.Z=1;s.V=s.C=0; return
            if c==0o051: t=(~v)&M; s.wr(l,t,byte); s.nz(t,byte); s.V=0; s.C=1; return
            if c==0o052: t=(v+1)&M; s.wr(l,t,byte); s.nz(t,byte); s.V=1 if v==SB-1 else 0; return
            if c==0o053: t=(v-1)&M; s.wr(l,t,byte); s.nz(t,byte); s.V=1 if v==SB else 0; return
            if c==0o054: t=(-v)&M; s.wr(l,t,byte); s.nz(t,byte); s.V=1 if t==SB else 0; s.C=1 if t else 0; return
            if c==0o055: t=v+s.C; s.V=1 if (v==SB-1 and s.C) else 0; s.C=1 if t>M else 0; t&=M; s.wr(l,t,byte); s.nz(t,byte); return
            if c==0o056: t=v-s.C; s.V=1 if (v==SB and s.C) else 0; s.C=1 if (v==0 and s.C) else 0; t&=M; s.wr(l,t,byte); s.nz(t,byte); return
            if c==0o057: s.nz(v,byte); s.V=s.C=0; return
            if c==0o060: t=((v>>1)|(SB if s.C else 0))&M; s.C=v&1; s.wr(l,t,byte); s.nz(t,byte); s.V=s.N^s.C; return
            if c==0o061: t=((v<<1)|s.C)&M; s.C=1 if v&SB else 0; s.wr(l,t,byte); s.nz(t,byte); s.V=s.N^s.C; return
            if c==0o062: t=((v>>1)|(v&SB))&M; s.C=v&1; s.wr(l,t,byte); s.nz(t,byte); s.V=s.N^s.C; return
            if c==0o063: t=(v<<1)&M; s.C=1 if v&SB else 0; s.wr(l,t,byte); s.nz(t,byte); s.V=s.N^s.C; return
            if c==0o067: t=0xffff if s.N else 0; s.wr(l,t,0); s.Z=0 if s.N else 1; return
        if i==0 : raise Halt('HALT at %o'%pc)
        if 0o240<=i<=0o277:
            f=i&15; v=1 if i&0o20 else 0
            if f&1: s.C=v
            if f&2: s.V=v
            if f&4: s.Z=v
            if f&8: s.N=v
            return
        if i==0o240 or i==0: return
        if (i&0o177400)==0o104000: return  # EMT: ROM call ignored
        if i in (0o2,0o6): r[7]=s.pop(); s.pop(); return
        raise Halt('unimpl %o at %o'%(i,pc))
