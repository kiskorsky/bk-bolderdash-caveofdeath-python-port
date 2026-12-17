import struct,sys
d=open(''+(sys.argv[3] if len(sys.argv)>3 else 'Cave_Of_Dead.bin')+'','rb').read()
BASE=struct.unpack('<H',d[:2])[0]; mem=bytearray(65536); mem[BASE:BASE+len(d)-4]=d[4:]
mem[0o720:0o720+(0o37664-0o1004)]=mem[0o1004:0o37664]
def w(a): return mem[a]|(mem[a+1]<<8)
R=['R0','R1','R2','R3','R4','R5','SP','PC']
def op(mode,reg,pc):
    # returns (text, newpc)
    r=R[reg]
    if reg==7:
        if mode==2: v=w(pc);return '#%o'%v,pc+2
        if mode==3: v=w(pc);return '@#%o'%v,pc+2
        if mode==6: v=w(pc);return '%o'%((pc+2+v)&0xffff),pc+2
        if mode==7: v=w(pc);return '@%o'%((pc+2+v)&0xffff),pc+2
    if mode==0:return r,pc
    if mode==1:return '(%s)'%r,pc
    if mode==2:return '(%s)+'%r,pc
    if mode==3:return '@(%s)+'%r,pc
    if mode==4:return '-(%s)'%r,pc
    if mode==5:return '@-(%s)'%r,pc
    v=w(pc);sv=v-65536 if v&0x8000 else v
    if mode==6:return '%o(%s)'%(v,r),pc+2
    return '@%o(%s)'%(v,r),pc+2
two={1:'MOV',2:'CMP',3:'BIT',4:'BIC',5:'BIS',6:'ADD',0o11:'MOVB',0o12:'CMPB',0o13:'BITB',0o14:'BICB',0o15:'BISB',0o16:'SUB'}
one={0o0050:'CLR',0o0051:'COM',0o0052:'INC',0o0053:'DEC',0o0054:'NEG',0o0055:'ADC',0o0056:'SBC',0o0057:'TST',0o0060:'ROR',0o0061:'ROL',0o0062:'ASR',0o0063:'ASL',0o0003:'SWAB',0o0001:'JMP',0o0067:'SXT'}
br={0o000400:'BR',0o001000:'BNE',0o001400:'BEQ',0o002000:'BGE',0o002400:'BLT',0o003000:'BGT',0o003400:'BLE',0o100000:'BPL',0o100400:'BMI',0o101000:'BHI',0o101400:'BLOS',0o102000:'BVC',0o102400:'BVS',0o103000:'BCC',0o103400:'BCS'}
def dis(pc):
    i=w(pc);p=pc+2
    if i==0:return 'HALT',p
    sp={1:'WAIT',2:'RTI',3:'BPT',4:'IOT',5:'RESET',6:'RTT'}
    if i in sp:return sp[i],p
    if i==0o240:return 'NOP',p
    if 0o241<=i<=0o277:
        n=['C','V','Z','N'];s=''.join(n[k] for k in range(4) if i&(1<<k));return ('SE' if i&0o20 else 'CL')+s,p
    t=i>>12;b=(i>>15)&1
    if (i&0o77777)>>12 in two:
        m=(i>>12)&0o17
        if m in two:
            s,p=op((i>>9)&7,(i>>6)&7,p);dd,p=op((i>>3)&7,i&7,p);return '%s %s,%s'%(two[m],s,dd),p
    if (i>>9)==0o004:
        d,p=op((i>>3)&7,i&7,p);return 'JSR %s,%s'%(R[(i>>6)&7],d),p
    if (i>>3)==0o00020: return 'RTS %s'%R[i&7],p
    if (i>>9)==0o070 or (i>>9)==0o071 or (i>>9)==0o072 or (i>>9)==0o073:
        n={0o070:'MUL',0o071:'DIV',0o072:'ASH',0o073:'ASHC'}[i>>9];d,p=op((i>>3)&7,i&7,p);return '%s %s,%s'%(n,d,R[(i>>6)&7]),p
    if (i>>9)==0o074:
        d,p=op((i>>3)&7,i&7,p);return 'XOR %s,%s'%(R[(i>>6)&7],d),p
    if (i>>6)==0o077 and False:pass
    if (i>>9)==0o077:
        o=i&63;return 'SOB %s,%o'%(R[(i>>6)&7],(p-2*o)&0xffff),p
    h=i&0o100377
    hb=(i>>8)<<8
    key=i&0o177400
    if key in br:
        o=i&255;o=o-256 if o&128 else o;return '%s %o'%(br[key],(p+2*o)&0xffff),p
    k=(i>>6)&0o1777
    for base,nm in list(one.items()):
        if (i>>6)&0o777==base&0o777 and ((i>>15)&1)==((base>>9)&1 if base>0o777 else 0) :
            pass
    c=(i>>6)&0o777
    names={0o001:'JMP',0o003:'SWAB',0o050:'CLR',0o051:'COM',0o052:'INC',0o053:'DEC',0o054:'NEG',0o055:'ADC',0o056:'SBC',0o057:'TST',0o060:'ROR',0o061:'ROL',0o062:'ASR',0o063:'ASL',0o064:'MARK',0o067:'SXT'}
    if c in names:
        n=names[c]+('B' if (i>>15)&1 and c not in(1,3,0o64,0o67) else '')
        d,p=op((i>>3)&7,i&7,p);return '%s %s'%(n,d),p
    if (i&0o177400)==0o104000:return 'EMT %o'%(i&255),p
    if (i&0o177400)==0o104400:return 'TRAP %o'%(i&255),p
    return '.WORD %o'%i,p
if __name__=='__main__':
    a=int(sys.argv[1],8);e=int(sys.argv[2],8)
    while a<e:
        t,n=dis(a);print('%06o: %s'%(a,t));a=n
