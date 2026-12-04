import time
from epics import caget, caput

channel = 'Y1:RDS-OUTS_V1'
levels = [1600, 3200, 4800, 1600, 3200, 4800]
on_time = 30
off_time = 30
log_file = time.strftime('/home/controls/wt_charge_out/v1_steps_%Y%m%d_%H%M%S.csv')

def log(event):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%S')},{caget('Y1:DAQ-DC0_GPS'):.0f},{event},{caget(channel + '_OFFSET')},{caget(channel + '_SW2R')}"
    print(line)
    with open(log_file, 'a') as f:
        f.write(line + '\n')

def set_offset(value):
    caput(channel + '_OFFSET', value, wait=True)

def output_on():
    caput(channel + '_SW2S', int(caget(channel + '_SW2R')) | 1024, wait=True)

def output_off():
    caput(channel + '_SW2S', int(caget(channel + '_SW2R')) & ~1024, wait=True)

def main():
    if caget(channel + '_SW2R') != 768 or caget(channel + '_OFFSET') != 0 or caget('Y1:RDS-OUTS_DRVON') != 0:
        print('V1 not at rest (need SW2R 768, OFFSET 0, DRVON off): not starting')
        return
    if input('Rotor still, nothing else driving? Type yes to start: ') != 'yes':
        return
    try:
        output_on()
        log('output_on')
        time.sleep(60)
        for level in levels:
            set_offset(level)
            log(level)
            time.sleep(on_time)
            set_offset(0)
            log(0)
            time.sleep(off_time)
    finally:
        set_offset(0)
        time.sleep(2)
        output_off()
        log('end')

if __name__ == '__main__':
    main()
