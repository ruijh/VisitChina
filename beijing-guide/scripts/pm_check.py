from pathlib import Path
import sys
r=Path(__file__).resolve().parents[1]
b=(r/'data'/'geo'/'ofm-root-directory.bin').read_bytes()
print('len',len(b),'first',b[:40].hex())
def v(p):
 x=s=0
 for i in range(10):
  c=b[p+i];x|=(c&127)<<s
  if c<128:return x,i+1
  s+=7
 return x,10
n,p=v(0);print('count',n,'p',p)
for i in range(8):
 x,j=v(p);p+=j;print('tid',x,'p',p)
for i in range(8):
 x,j=v(p);p+=j;print('offset',x,'p',p)
for i in range(8):
 x,j=v(p);p+=j;print('len',x,'p',p)
