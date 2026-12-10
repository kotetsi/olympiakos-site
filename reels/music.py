import numpy as np, wave, sys
SR=44100; DUR=float(sys.argv[2]) if len(sys.argv)>2 else 23.0; BPM=120; B=60/BPM
n=int(SR*DUR); out=np.zeros(n)
t_all=np.arange(n)/SR
def add(sig,start):
    i=int(start*SR); j=min(n,i+len(sig)); 
    if i<n: out[i:j]+=sig[:j-i]
def env(L,a=.005,d=None):
    t=np.arange(int(L*SR))/SR; e=np.minimum(1,t/a)
    return e*np.exp(-t/(d or L/4)),t
def kick():
    e,t=env(.35,.002,.12); f=50+90*np.exp(-t*30); return .9*e*np.sin(2*np.pi*np.cumsum(f)/SR)
rng=np.random.default_rng(1)
def hat(o=False):
    e,t=env(.25 if o else .06,.001,.08 if o else .015); x=rng.standard_normal(len(t)); x=np.diff(x,prepend=0); return .18*e*x
def clap():
    e,t=env(.2,.001,.06); x=rng.standard_normal(len(t)); return .35*e*x*(1+.5*np.sin(2*np.pi*180*t))
def tone(f,L,vol,shape='saw',d=None):
    e,t=env(L,.01,d or L/2)
    ph=(f*t)%1; s=(2*ph-1) if shape=='saw' else np.sign(np.sin(2*np.pi*f*t))
    return vol*e*s
# Am – F – C – G (i–VI–III–VII)
prog=[(57,[57,60,64]),(53,[53,57,60]),(48,[48,52,55]),(55,[55,59,62])]
mf=lambda m:440*2**((m-69)/12)
bars=int(DUR/(4*B))+1
for bar in range(bars):
    root,ch=prog[bar%4]; t0=bar*4*B
    for k in range(4):
        add(kick(),t0+k*B)
        if k in(1,3): add(clap(),t0+k*B)
    for k in range(8): add(hat(k%2==1),t0+k*B/2)
    for k in range(8): add(tone(mf(root-24),B/2*.9,.22,'square',.12),t0+k*B/2)
    for m in ch: add(tone(mf(m),4*B,.05,'saw',1.2),t0)
    # μελωδικό arpeggio
    for k in range(16): add(tone(mf(ch[k%3]+12),B/4*.8,.045,'square',.05),t0+k*B/4)
# απλό low-pass για τα πρίμα της saw
from numpy.fft import rfft,irfft
X=rfft(out); fr=np.fft.rfftfreq(n,1/SR); X*=1/(1+(fr/6000)**4); out=irfft(X,n)
fade=int(1.5*SR); out[-fade:]*=np.linspace(1,0,fade); out[:int(.05*SR)]*=np.linspace(0,1,int(.05*SR))
out=np.tanh(out*1.4); out/=np.max(np.abs(out))*1.12
s=(out*32767).astype(np.int16); st=np.stack([s,s],1)
w=wave.open(sys.argv[1],'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes()); w.close()
