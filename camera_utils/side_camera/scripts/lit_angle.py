import numpy as np, cv2, sys
S='/tmp/claude-1000/-home-controls-rds-code-Decay-Sail/2eeb43e6-6f49-4bc7-8941-63693ebc1708/scratchpad/'
D='/home/controls/wt_sidecam/camera_utils/side_camera/spin/'
tag=sys.argv[1]; fn=D+tag
cap=cv2.VideoCapture(fn+'.avi'); rows=[]
i=0
while True:
    ok,f=cap.read()
    if not ok: break
    g=f[:,:,0] if f.ndim==3 else f
    w=g[366:388,460:482].astype(float); bg=np.median(g[330:420,420:520])
    rows.append((i,w.max()-bg,(w-bg).clip(0).sum(),bg)); i+=1
cap.release()
a=np.array(rows); np.save(S+'lit_'+tag.split('_')[1]+'.npy',a); print(tag,'frames',len(a))
