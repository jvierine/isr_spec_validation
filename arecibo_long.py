"""Long pulse ACFs and range-lag weights for the Arecibo topside."""
import sys
import digital_rf
import h5py
import numpy as np
from arecibo_example import FS,IPP,TX,N,GATES,R
from scipy import fft

def run(directory,output):
    reader=digital_rf.DigitalRFReader(directory)
    first,_=reader.get_bounds('ch')
    if first!=36574175850000000:
        raise ValueError('Unexpected record')
    data=[]
    for i in range(1067):
        z=reader.read_vector_1d(first+i*IPP,IPP,'ch')[TX:]
        t=z[:N]
        if abs(t.mean())<.8*abs(t).max():
            raise ValueError('Expected uncoded pulse')
        # Fixed 5 us boxcar receiver for the uncoded pulse.
        v=z[:(len(z)//125)*125].reshape(-1,125).sum(1)/np.sqrt(125)
        gates=np.lib.stride_tricks.sliding_window_view(v,88)[GATES[::4]//125]
        corr=fft.ifft(abs(fft.fft(gates,176,axis=1))**2,axis=1)
        data.append(corr[:,2:82:2]/np.arange(86,6,-2))
    with h5py.File(output,'x') as h:
        h['range_km']=R[::4]
        h['lag_us']=np.arange(10,401,10)
        h['acf']=np.asarray(data)

if __name__=='__main__':
    run(*sys.argv[1:])
