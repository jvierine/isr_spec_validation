"""Range and lag response of the coded Arecibo voltage decoder."""
import sys
import digital_rf
import h5py
import numpy as np
from scipy import fft, constants
from arecibo_example import FS, N, IPP, TX


def response(tx, delay):
    # For each 5 us receive block correlate its replica with the full pulse.
    size = 2*N
    blocks = np.zeros((88, size), dtype=np.complex64)
    blocks[:, :125] = tx.reshape(88,125)
    spectrum = fft.fft(blocks, axis=1, overwrite_x=True, workers=4)
    corr = fft.ifft(spectrum.conj()*fft.fft(tx,size), axis=1, workers=4)
    a = corr[np.arange(88)[:,None], (125*np.arange(88)[:,None]-delay)%size]/125
    # Non-circular sum over all paired receive blocks at each delay.
    return fft.ifft(abs(fft.fft(a,176,axis=0,workers=4))**2,axis=0,workers=4)[:88]/np.arange(88,0,-1)[:,None]


def run(directory, output):
    reader = digital_rf.DigitalRFReader(directory)
    first,last = reader.get_bounds('ch')
    if first != 36574175850000000:
        raise ValueError('Unexpected recording')
    delay = np.arange(-N,N+1,5)
    kernel = np.zeros((88,len(delay)),complex)
    count=0
    for i in range((last-first+1)//IPP):
        tx=reader.read_vector_1d(first+i*IPP+TX,N,'ch')
        if abs(tx).max()<1000 or abs(tx.mean())>=.8*abs(tx).max():
            continue
        kernel += response(tx/np.sqrt(np.mean(abs(tx)**2)),delay)
        count+=1
        if count%200==0:
            print(count,flush=True)
    if count!=1533:
        raise ValueError('Incomplete code set')
    kernel/=count
    with h5py.File(output,'x') as h:
        h['range_offset_km']=delay*constants.c/(2*FS*1000)
        h['lag_us']=np.arange(88)*5
        h['response']=kernel
        h.attrs['coded_pulses']=count
        h.attrs['offset']='scatterer minus receive gate'


if __name__=='__main__':
    run(*sys.argv[1:])
