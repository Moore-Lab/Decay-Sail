import numpy as np, cv2, os
S='/tmp/claude-1000/-home-controls-rds-code-Decay-Sail/2eeb43e6-6f49-4bc7-8941-63693ebc1708/scratchpad/'
D='/home/controls/wt_sidecam/camera_utils/side_camera/spin/'
fn=D+'side_gps1478979621_spin_laser_nd3_1ms'
c=np.genfromtxt(fn+'.csv',delimiter=',',skip_header=1); t=c[:,1]-c[0,1]
w=np.load(S+'wing_LR.npy'); seg=np.where((t>=155.5)&(t<=198.6))[0]; k=int(np.argmin(w[1])); bi=seg[0]+k
print('segment frames',len(seg),'wing_LR frames',w.shape[1],'k',k,'left tip x %.1f right %.1f'%(w[1,k],w[2,k]),'frame',bi,'t=%.1f'%t[bi])
X0,X1,Y0,Y1=430,540,330,405
cap=cv2.VideoCapture(fn+'.avi'); i=0; best=None
while True:
    ok,f=cap.read()
    if not ok: break
    if i==bi: g=(f[:,:,0] if f.ndim==3 else f); best=g[Y0:Y1,X0:X1].copy(); break
    i+=1
cap.release()
np.save(S+'bg_1117_fullext.npy',best)
new=np.load(S+'new_spot_unsat.npy')          # crop 400:560 x 300:460 avg of 31 unsaturated frames
old=None
try:
    import glob; o=sorted(glob.glob('/home/controls/wt_sidecam/camera_utils/side_camera/spot/*.npy')); print('old spot npy candidates',len(o))
except Exception as e: print(e)
K=8; H,W=best.shape
bg=np.clip(best.astype(float)/best.max()*255,0,255).astype(np.uint8)
img=cv2.cvtColor(cv2.resize(bg,(W*K,H*K),interpolation=cv2.INTER_NEAREST),cv2.COLOR_GRAY2BGR)
# today's spot: map crop coords (400,300) -> overlay crop (X0,Y0)
sp=new-np.median(new); pk=sp.max()
full=np.zeros((1024,1280)); full[300:460,400:560]=sp; sp=full[Y0:Y1,X0:X1]
mask=sp>0.10*pk; half=(sp>=0.5*pk).astype(np.uint8)
mk=cv2.resize(mask.astype(np.uint8),(W*K,H*K),interpolation=cv2.INTER_NEAREST).astype(bool)
img[mk]=(0,0,220)
cnts,_=cv2.findContours(cv2.resize(half,(W*K,H*K),interpolation=cv2.INTER_NEAREST),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
cv2.drawContours(img,cnts,-1,(0,255,255),1)
# 11-17 spot outline (ND3 glint avg at 470.7,376.2; half-max ~4x6 px) as a green ellipse
cv2.ellipse(img,(int((470.7-X0)*K),int((376.2-Y0)*K)),(2*K,3*K),0,0,360,(0,200,0),1)
ax=int((483.2-X0)*K); cv2.line(img,(ax,0),(ax,H*K),(255,200,0),1); cv2.putText(img,'axis',(ax+4,14),cv2.FONT_HERSHEY_SIMPLEX,0.45,(255,200,0),1)
pxmm=9.3
for r,lab in [(1.88,'1.88'),(0.88,'r=0.88')]:
    x=int((483.2-r*pxmm-X0)*K); cv2.line(img,(x,H*K-40),(x,H*K-25),(0,255,0),1); cv2.putText(img,lab,(x-14,H*K-44),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,0),1)
cx=(sp*(sp>0.5*pk)*np.indices(sp.shape)[1]).sum()/(sp*(sp>0.5*pk)).sum()+X0
x=int((cx-X0)*K); cv2.line(img,(x,H*K-40),(x,H*K-25),(0,0,255),1); cv2.putText(img,'%.2f'%((483.2-cx)/pxmm),(x-14,H*K-58),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
cv2.line(img,(10,H*K-12),(10+int(pxmm*K),H*K-12),(255,255,255),2); cv2.putText(img,'1 mm',(12,H*K-18),cv2.FONT_HERSHEY_SIMPLEX,0.45,(255,255,255),1)
img=cv2.copyMakeBorder(img,44,0,0,0,cv2.BORDER_CONSTANT,value=(0,0,0)); H2=H*K+44
cv2.putText(img,'red: 11-27 ND2 spot (31 unsat frames, >10% peak); yellow: half-max; green: 11-17 spot',(8,16),cv2.FONT_HERSHEY_SIMPLEX,0.45,(230,230,230),1)
cv2.putText(img,'grey: 11-17 backlit wing at full extension -- ASSUMES camera unmoved since 11-17 (not verified)',(8,36),cv2.FONT_HERSHEY_SIMPLEX,0.45,(80,200,255),1)
out='/home/controls/wt_sidecam/camera_utils/side_camera/spot/review_1127/'; os.makedirs(out,exist_ok=True)
cv2.imwrite(out+'20_spot_1127_on_1117_full_wing_overlay_x8.png',img); print('saved',out+'20_spot_1127_on_1117_full_wing_overlay_x8.png','new spot half-max centroid x %.1f -> r %.2f mm'%(cx,(483.2-cx)/pxmm))
