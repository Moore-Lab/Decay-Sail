import time
from epics import caget, caput
import numpy as np

#V1 channel name:
channel = 'Y1:RDS-OUTS_V1'

# this dictionary stores the count we will be applying.
# get rid of dictionary and just store value?
electrode_offset = {'Y1:RDS-OUTS_V1':0} 

def set_electrode_offset(offset):
    caput(f'{channel}_OFFSET', float(offset[channel]), wait=True, timeout=2.0) 
    print(f'Set {channel} OFFSET to {offset[channel]} counts')

def zero_electrodes():
    zero = {channel: 0.0}
    set_electrode_offset(zero)

#PV = 'Y1:RDS-OUTS_DRV' #PV: IOC prefix for oscillator module
PV_ON = 'Y1:RDS-OUTS_DRVON'
#TRAMP_PV = f'{PV}_TRAMP' # ramp time for freq and/or gain (s)

def shutdown():
    zero_electrodes()
    caput(PV_ON, 0) # 


def main():
#    caput(TRAMP_PV, 0.0) # not sure if this is necessary
#    time.sleep(1.5)
    set_electrode_offset(electrode_offset)
    caput(PV_ON, 1)
    time.sleep(5)
    shutdown()

if __name__== '__main__':
    main()