import time
from epics import caget, caput
import numpy as np
import awg

#V1 channel name:
channel = 'Y1:RDS-OUTS_V1'

#parameters for sweep
lowFreq = 29.5 # frequency in cycles per second
highFreq = 34.5
offset = 6400 # offset in counts
sweeptime = 60

# this dictionary stores the count we will be applying.
# get rid of dictionary and just store value?
electrode_offset = {'Y1:RDS-OUTS_V1':0} 

def set_electrode_offset(offset):
    caput(f'{channel}_OFFSET', float(offset[channel]), wait=True, timeout=2.0) 
    print(f'Set {channel} OFFSET to {offset[channel]} counts')

def zero_electrodes():
    zero = {channel: 0.0}
    set_electrode_offset(zero)

#Notes on parameters: correct phase/sweeptime/start?
# also documentation doesn't entirely match awg_waveform_drive.py (figure out ramptype vs amplramp/freqramp)
def build_excitation(amp, start):
    if offset - abs(amp) < 0 or offset + abs(amp) > 12800:
        print("Amplitude too high")
    else:
        swept_sine = awg.SweptSine(channel, ampl1=amp, freq1=lowFreq, phase1=0, offset1=offset, ampl2=amp, freq2=highFreq, phase2=0, offset2=offset, ramptype='linear', start=start, sweeptime=sweeptime)
        swept_sine.set_phase_in(ramp='linear', ramptime=0.5)
        return(swept_sine)

def shutdown(): # turns off set_electrode_offset
    zero_electrodes()
    caput('Y1:RDS-OUTS_V1_SW2S', 768, wait=True) # off

def stop_all(exc): # turns off wave created through build_excitation
    exc.stop(ramptime=0)
    caput('Y1:RDS-OUTS_V1_SW2S', 768, wait=True) # off: necessary?

def main():
    exc = build_excitation(3200,0)
    exc.start(ramptime=0,wait=False)
    caput('Y1:RDS-OUTS_V1_SW2S', 1792, wait=True) # on: necessary?
    time.sleep(sweeptime)
    stop_all(exc)


if __name__== '__main__':
    main()