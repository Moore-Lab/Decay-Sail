import numpy as np, cv2
S='/tmp/claude-1000/-home-controls-rds-code-Decay-Sail/2eeb43e6-6f49-4bc7-8941-63693ebc1708/scratchpad/'
fn='/home/controls/spinup/2026-11-27/laser/spot_check/side_lights_off/side_gps1479841105_lights_off_nd2_1ms.avi'
cap=cv2.VideoCapture(fn); frames=[]; st=[]
while True:
    ok,f=cap.read()
    if not ok: break
    g=(f[:,:,0] if f.ndim==3 else f); c=g[300:460,400:560].copy(); frames.append(c)
    st.append((c.max(),(c>=254).sum(),np.median(c)))
cap.release(); F=np.array(frames); st=np.array(st); print('frames',len(F),'crop 400:560 x 300:460')
mx=st[:,0]; print('max per frame: median %d, >40: %d, saturated: %d'%(np.median(mx),(mx>40).sum(),(st[:,1]>0).sum()))
# glints = top 10 frames by summed brightness in crop; unsaturated bright = max in 150..250
ssum=F.astype(float).sum(axis=(1,2)); top=np.argsort(ssum)[-10:]
unsat=np.where((mx>=120)&(mx<=250))[0]; print('unsaturated bright frames (120-250):',len(unsat))
def cen(img,thr):
    m=img.astype(float)-np.median(img); m[m<thr]=0; ys,xs=np.indices(m.shape); w=m.sum()
    return xs[m>0].min()+400 if w==0 else ((m*xs).sum()/w+400,(m*ys).sum()/w+300)
for name,idx in [('glint top10',top),('unsat',unsat)]:
    if len(idx)==0: continue
    avg=F[idx].astype(float).mean(axis=0); cx,cy=cen(avg,avg.max()*0.5)
    # FWHM extents
    m=avg-np.median(avg); half=m>=m.max()/2; ys,xs=np.where(half)
    print('%s: n=%d peak %.0f centroid(half-max) (%.1f, %.1f) half-max extent x %d..%d (%d px) y %d..%d (%d px)'%(name,len(idx),m.max(),cx,cy,xs.min()+400,xs.max()+400,xs.max()-xs.min()+1,ys.min()+300,ys.max()+300,ys.max()-ys.min()+1))
    np.save(S+'new_spot_%s.npy'%name.split()[0],avg)
# per-frame centroid of bright frames (position stability)
pk=[]
for i in np.where(mx>60)[0]:
    cx,cy=cen(F[i],F[i].max()*0.5); pk.append((i,cx,cy,mx[i]))
pk=np.array(pk); print('bright-frame centroids: x %.2f +- %.2f, y %.2f +- %.2f (n=%d)'%(pk[:,1].mean(),pk[:,1].std(),pk[:,2].mean(),pk[:,2].std(),len(pk)))
np.save(S+'new_spot_pk.npy',pk)
