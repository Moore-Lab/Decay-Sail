#!/usr/bin/env python3
"""Fetch front-end channels for the laser series runs 11-16..12-06 from cymac1 NDS into <run>/fe/ as one h5 per channel.
Read-only (NDS fetch, local writes under ~/spinup only). Layout = lab_utils/fetch_data_to_h5.py: attrs channel/gps_start/gps_end/
sample_rate/created_utc, dataset 'data' float32 gzip-4, group 'segments' (index_start, length, gps_start) per contiguous finite run.
Usage: fe_fetch_runs.py WINDOWS_JSON [--plan] [--only RUNNAME]"""
import sys, os, json, time, datetime, numpy as np
WJ=sys.argv[1]; PLAN='--plan' in sys.argv; ONLY=sys.argv[sys.argv.index('--only')+1] if '--only' in sys.argv else None
ROOT='/home/controls/spinup'; CHUNK=600
EL=['Y1:RDS-OUTS_V%d_OUT_DQ'%i for i in (1,2,3,4)]+['Y1:RDS-OUTS_V%d_SWSTAT'%i for i in (1,2,3,4)]
PD=['Y1:RDS-PD_IN1_DQ']; LES=['Y1:RDS-LES_%s_IN1_DQ'%k for k in ('PIT','YAW','SUM')]
rows=json.load(open(WJ))
if not PLAN:
    import nds2, h5py
    conn=nds2.connection('cymac1',8088); conn.set_parameter('ALLOW_DATA_ON_TAPE','1'); conn.set_parameter('GAP_HANDLER','STATIC_HANDLER_NAN')
tot=0
for r in rows:
    if ONLY and r['run']!=ONLY: continue
    chans=EL+PD+(LES if 'LES' in r['chans'] else [])
    out=os.path.join(ROOT,r['run'],'fe'); g0,g1=r['g0'],r['g1']
    print("%s  FE %d-%d (%.2f h)  %d channels -> %s"%(r['run'],g0,g1,(g1-g0)/3600,len(chans),out))
    if PLAN:
        for ch in chans: print("    %s_%d_%d.h5"%(ch.replace(':','_'),g0,g1))
        continue
    os.makedirs(out,exist_ok=True); log=open(os.path.join(out,'fetch_log.txt'),'a')
    log.write("fetch start host %.3f (%s) run %s window FE %d-%d local %s-%s; FE-host offset used %.1f (start) %.1f (end) from %d logged pairs of this run; margin 120 s; NDS cymac1:8088 chunk %d s GAP NAN->segments; script fe_fetch_runs.py\n"%(time.time(),datetime.datetime.now().isoformat(timespec='seconds'),r['run'],g0,g1,datetime.datetime.fromtimestamp(r['h0']).isoformat(timespec='seconds'),datetime.datetime.fromtimestamp(r['h1']).isoformat(timespec='seconds'),r['off0'],r['off1'],r['n'],CHUNK)); log.flush()
    files={ch:None for ch in chans}; state={}
    for ch in chans:
        fn=os.path.join(out,"%s_%d_%d.h5"%(ch.replace(':','_'),g0,g1))
        f=h5py.File(fn,'w'); f.attrs['channel']=ch; f.attrs['gps_start']=g0; f.attrs['gps_end']=g1; f.attrs['created_utc']=datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        d=f.create_dataset('data',shape=(0,),maxshape=(None,),dtype='float32',chunks=True,compression='gzip',compression_opts=4)
        sg=f.create_group('segments'); si=sg.create_dataset('index_start',shape=(0,),maxshape=(None,),dtype='int64',chunks=True)
        sl=sg.create_dataset('length',shape=(0,),maxshape=(None,),dtype='int64',chunks=True); st=sg.create_dataset('gps_start',shape=(0,),maxshape=(None,),dtype='float64',chunks=True)
        state[ch]=dict(f=f,d=d,si=si,sl=sl,st=st,fn=fn,n=0,nan=0,fs=None,segs=0,open_seg=False)
    def app(ds,arr):
        n0=ds.shape[0]; ds.resize((n0+len(arr),)); ds[n0:]=arr; return n0
    t=g0; nfail=0
    while t<g1:
        stop=min(g1,t+CHUNK)
        try: bufs=conn.fetch(t,stop,chans)
        except Exception as e:
            log.write("fetch FAILED %d-%d: %s\n"%(t,stop,str(e)[:200])); log.flush(); nfail+=1
            for ch in chans: state[ch]['open_seg']=False
            t=stop; continue
        for b in bufs:
            s=state[b.channel.name]; x=b.data.astype('float32'); fs=b.sample_rate
            if s['fs'] is None: s['fs']=fs; s['f'].attrs['sample_rate']=fs
            tb=b.gps_seconds+b.gps_nanoseconds*1e-9; m=np.isfinite(x); s['nan']+=int((~m).sum())
            if m.all() and s['open_seg']:
                app(s['d'],x); s['sl'][-1]+=x.size; s['n']+=x.size; continue
            idx=np.flatnonzero(m)
            if idx.size==0: s['open_seg']=False; continue
            cuts=np.flatnonzero(np.diff(idx)>1)+1
            for a,e in zip(np.r_[0,cuts],np.r_[cuts,idx.size]):
                i0=idx[a]; i1=idx[e-1]+1; xr=x[i0:i1]; k=app(s['d'],xr); s['n']+=xr.size
                app(s['si'],[k]); app(s['sl'],[xr.size]); app(s['st'],[tb+i0/fs]); s['segs']+=1
            s['open_seg']=bool(m[-1])
        t=stop
    for ch in chans:
        s=state[ch]; s['f'].close(); sz=os.path.getsize(s['fn']); tot+=sz
        log.write("%s fs %s samples %d (expected %d) nan_dropped %d segments %d bytes %d\n"%(os.path.basename(s['fn']),s['fs'],s['n'],int((g1-g0)*(s['fs'] or 0)),s['nan'],s['segs'],sz))
        print("    %-50s fs %5s n %10d/%10d nan %d segs %d  %.1f MB"%(os.path.basename(s['fn']),s['fs'],s['n'],int((g1-g0)*(s['fs'] or 0)),s['nan'],s['segs'],sz/1e6))
    log.write("fetch end host %.3f; chunk failures %d\n"%(time.time(),nfail)); log.close()
print("done; total bytes written %.2f GB"%(tot/1e9) if not PLAN else "plan only, nothing fetched")
