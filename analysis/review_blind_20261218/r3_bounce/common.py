import os, numpy as np, pandas as pd
RD=os.path.expanduser("~/Library/CloudStorage/Dropbox/Microspheres/TFINER/data/spinup/2026-12-04/laser/nd2_alt_420_L3200_cbm")
OUT=__import__('os').path.dirname(__import__('os').path.abspath(__file__))
def fe(c): return RD+f"/fe/Y1_RDS-{c}_1480468629_1480521890.h5"
GPS0=1480468629
def series():
    s=pd.read_csv(RD+"/series.csv")
    l=pd.read_csv(RD+"/laser.csv"); st=l[l.event=='set'].set_index('pair').state
    s['laser']=s.pair.map(st); return s
