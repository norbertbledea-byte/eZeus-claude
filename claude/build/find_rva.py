import struct,re,sys
def secs(d):
    pe=struct.unpack_from('<I',d,0x3c)[0]; n=struct.unpack_from('<H',d,pe+6)[0]; opt=struct.unpack_from('<H',d,pe+20)[0]
    o=pe+24+opt; out=[]
    for i in range(n):
        name,vs,va,rs,rp=struct.unpack_from('<8sIIII',d,o+i*40)[:5]; out.append((va,vs,rp,rs))
    return out
def r2o(S,r):
    for va,vs,rp,rs in S:
        if va<=r<va+max(vs,rs): return r-va+rp
def o2r(S,o):
    for va,vs,rp,rs in S:
        if rp<=o<rp+rs: return o-rp+va
old=open(sys.argv[1],'rb').read(); new=open('eZeus-map.exe','rb').read()
So,Sn=secs(old),secs(new)
rva=int(sys.argv[2],16); fo=r2o(So,rva)
for L in (32,24,16,12):
    for back in (L//2, L-4, 4):
        pat=old[fo-back:fo-back+L]
        hits=[m.start() for m in re.finditer(re.escape(pat),new)]
        if len(hits)==1:
            nr=o2r(Sn,hits[0]+back); print('match L',L,'new rva',hex(nr)); 
            t=0x140000000+nr; best=None
            for line in open('eZeus-map.map',errors='replace'):
                p=line.split()
                if len(p)>=4 and re.fullmatch(r'[0-9a-f]{16}',p[2]):
                    a=int(p[2],16)
                    if a<=t and (best is None or a>best[0]): best=(a,p[1],p[-1])
            print(hex(t-best[0]),best[1],best[2]); sys.exit()
print('no unique match')
