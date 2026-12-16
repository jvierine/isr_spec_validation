"""Joint four-ion inversion of the measured coded and long-pulse complex ACFs."""
import sys
import numpy as np
import h5py
from scipy import constants as c, sparse
from scipy.special import expit
from scipy.optimize import least_squares
from calculate import spectrum
from arecibo_profile import range_operator


def stats(a):
    y = np.concatenate([a.real,a.imag],2).astype(float)
    mean = y.mean(0)
    z = (y-mean).transpose(1,2,0)
    cov = z@z.transpose(0,2,1)/(len(y)*(len(y)-1))
    leave = np.array([(len(y)*mean-y[block].sum(0))/(len(y)-len(block))
                      for block in np.array_split(np.arange(len(y)),12)])
    return mean,cov,leave


def run(measurements, long, profile, ambiguity, output):
    li = np.arange(16,99,3)
    if long == '--stats':
        with h5py.File(measurements) as h:
            r,lag=h['range_km'][:],h['lag_us'][:]
            a,ca,b,cb=[h[g+'/'+k][:] for g in ('coded','long') for k in ('measured','covariance')]
            np.testing.assert_allclose(h['long/range_km'][:],r[li*2])
            np.testing.assert_allclose(h['coded/range_km'][:],r[:len(a)])
            aj,bj=[],[]
    else:
        with h5py.File(measurements) as h, h5py.File(long) as lp:
            step = h['range_km'][2]-h['range_km'][0]
            r = h['range_km'][0]+np.arange(214)*step
            lag = lp['lag_us'][:]
            np.testing.assert_array_equal(lag,h['lag_us'][1:81:2])
            a,ca,aj = stats(h['acf_per_pulse'][:,::2,1:81:2])
            b,cb,bj = stats(lp['acf'][:,li])
            np.testing.assert_allclose(lp['range_km'][:][li],r[li*2])
    step=r[1]-r[0]
    with h5py.File(profile) as p:
        gain = p['calibration/gain'][()]
        pr = p['calibration/range_km'][:]
        pf = p['calibration/frequency_hz'][:]
        base = np.interp(r,p['combined/range_km'][:],p['combined/ne_m3'][:])
    nc,nl,n = len(a),len(b),len(lag)
    data = np.vstack([a,b])
    cov = np.vstack([ca,cb])
    white = np.linalg.inv(np.linalg.cholesky(cov))
    # Approximate effective spacing of independent long pulse measurements.
    white[nc:] *= np.sqrt(36/66)
    op = range_operator(ambiguity,r,np.arange(10,440,5))
    idx = (np.arange(len(r))[:,None]*86+np.arange(0,80,2)).ravel()
    coded = op[idx[:nc*n]][:,idx]
    # Rectangle overlap versus scatterer delay for each nonzero lag.
    width = (440-lag)*c.c*1e-9/2
    delta = r[:,None]-r[li*2]
    tri = np.zeros((len(r),nl,n))
    for u in np.arange(-.975,1,.05):
        tri += (1-abs(u))*np.maximum(0,1-abs(delta[:,:,None]+u*step)/width)
    tri /= tri.sum(0)
    i,j,k = np.nonzero(tri)
    longop = sparse.csr_matrix((tri[i,j,k],(j*n+k,i*n+k)),shape=(nl*n,len(r)*n))
    op = sparse.vstack([coded,longop]).tocsr()
    # Local power is in the same units as the calibrated coded fit.
    freq = np.arange(-80000,80001,500.)
    design = np.exp(2j*np.pi*freq[:,None]*lag*1e-6)*(500/200000)
    grids = [np.r_[r[:34:2],r[36:76:4],r[81::9],r[-1]],
             *[np.r_[r[:61:6],r[70:210:12],r[-1]]]*3,
             *[np.linspace(300,1350,12)]*2]
    basis = [np.array([np.interp(r,g,v) for v in np.eye(len(g))]).T for g in grids]
    sizes = list(map(len,grids))
    cuts = np.cumsum([0]+sizes)
    penalty = sparse.block_diag([np.diff(np.eye(len(g)),2,axis=0)/s
                                 for g,s in zip(grids,[.12,.2,.25,.7,.12,.12])]).toarray()
    molecular = expit((190-r)/15)
    taper = np.clip((r-210)/90,0,1)
    def profiles(x):
        logn,t,ratio,v,h,he = [m@z for m,z in zip(basis,np.split(x[:-1],cuts[1:-1]))]
        hp = taper*h
        hep = taper*he*(1-hp)
        return np.array([np.exp(logn),1000*t,ratio,100*v,hp,hep])
    def intrinsic(params):
        ne,t,ratio,v,h,he = params
        heavy = 1-h-he
        ions = [(name,mass,q[:,None]) for name,mass,q in [
            ('NO+',30,heavy*molecular),('O+',16,heavy*(1-molecular)),('H+',1,h),('He+',4,he)]]
        shifted = freq-2*430e6*v[:,None]/c.c
        spec = spectrum(430e6,ne[:,None]*1e11,t[:,None],(t*ratio)[:,None],ions,shifted)[2]
        return (ne*(300/r)**2)[:,None]*(spec@design)*1e9
    def mix(z,x):
        q = (op@z.reshape(len(r)*n,-1)).reshape((nc+nl,n)+z.shape[2:])*gain
        q[nc:] *= np.exp(x[-1])
        return np.concatenate([q.real,q.imag],axis=1)
    def anchors(params):
        ne,t,ratio = params[:3]
        fp2 = np.interp(pr,r,ne)*1e11*c.e**2/(4*np.pi**2*c.epsilon_0*c.m_e)
        return ((fp2+3*(860e6/c.c)**2*c.k*np.interp(pr,r,t*ratio)/c.m_e)/pf**2-1)/.03
    constant = np.r_[np.ones(n),np.zeros(n)]
    def thermal(x):
        # One-sided soft penalties at temperature knots. Slopes in K per km.
        k=np.flatnonzero(grids[1]>=800)
        t=x[cuts[1]:cuts[2]][k]*1000
        q=x[cuts[2]:cuts[3]][k]
        dt=np.eye(len(x))[cuts[1]+k]*1000
        dq=np.eye(len(x))[cuts[2]+k]
        diff=np.diff(np.eye(len(k)),axis=0)/np.diff(grids[1][k])[:,None]
        v=np.r_[diff@t/2,diff@(t*q)/2,(q-1)/.10]
        J=np.vstack([diff@dt/2,diff@(q[:,None]*dt+t[:,None]*dq)/2,dq/.10])
        return np.minimum(v,0),J*(v<0)[:,None]
    def solve(x0,offset,limit=.95,strength=0.):
        W = white.copy()
        if offset:
            direction = W[nc:]@constant
            direction /= np.linalg.norm(direction,axis=1)[:,None]
            W[nc:] -= direction[:,:,None]*(direction[:,None,:]@W[nc:])
        def residual(x):
            p = profiles(x)
            diff = mix(intrinsic(p),x)-data
            return np.r_[np.einsum('ijk,ik->ij',W,diff).ravel(),penalty@x[:-1],anchors(p),strength*thermal(x)[0]]
        def jac(x):
            p = profiles(x)
            z = intrinsic(p)
            blocks,pl = [],[]
            for i,m in enumerate(basis):
                dx = x.copy()
                dx[cuts[i]:cuts[i+1]] += 1e-5
                temp = profiles(dx)
                dz = (intrinsic(temp)-z)/1e-5
                blocks.append(dz[:,:,None]*m[:,None,:])
                pl.append((anchors(temp)-anchors(p))[:,None]/1e-5 *
                          np.stack([np.interp(pr,r,col) for col in m.T],1))
            grad = mix(np.concatenate(blocks,2),x)
            last = mix(z,x)
            last[:nc] = 0
            return np.vstack([(W@np.concatenate([grad,last[:,:,None]],2)).reshape(data.size,-1),
                              np.pad(np.vstack([penalty,np.hstack(pl)]),((0,0),(0,1))),strength*thermal(x)[1]])
        bounds = (np.r_[np.repeat([-8,.15,.85,-5,0,0],sizes),0],
                  np.r_[np.repeat([6,6,5,5,.999,limit],sizes),10])
        sol = least_squares(residual,np.clip(x0,*bounds),jac=jac,bounds=bounds,ftol=1e-7,max_nfev=70)
        if not sol.success:
            raise RuntimeError(sol.message)
        p = profiles(sol.x)
        pred = mix(intrinsic(p),sol.x)
        if offset:
            direction = white[nc:]@constant
            delta = np.einsum('ijk,ik->ij',white[nc:],b-pred[nc:])
            background = (direction*delta).sum(1)/(direction**2).sum(1)
            pred[nc:] += background[:,None]*constant
        else:
            background = np.zeros(nl)
        print('fit',offset,limit,sol.cost,sol.nfev,np.exp(sol.x[-1]),flush=True)
        print(np.round(np.column_stack([r,p[1],p[1]*p[2],p[4],p[5]])[32:200:16],3),flush=True)
        return sol,p,pred,background
    x0 = np.r_[np.log(np.interp(grids[0],r,base)/1e11),np.clip((grids[1]-100)/350+.3,.3,2.),
               np.repeat([1.6,0,.15,.05],sizes[2:]),np.log(250)]
    sol,p,pred,bg = solve(x0,True)
    if long == '--stats':
        with h5py.File(measurements) as ref, h5py.File(output,'x') as out:
            np.testing.assert_allclose(sol.cost,ref.attrs['cost'],rtol=1e-5)
            out['range_km']=r
            out['lag_us']=lag
            for key,strength in [('baseline',0.),('weak',1.),('stronger',2.)]:
                fit,params,model,background=solve(sol.x,True,strength=strength) if strength else (sol,p,pred,bg)
                group=out.create_group(key)
                # Propagate only ACF noise through the penalized solution.
                # Projected backgrounds drop out of J. Keep the same effective
                # long-pulse sample size as the fit and hold active bounds fixed.
                free=fit.active_mask==0
                J=fit.jac[:,free]
                influence=np.linalg.pinv(J)[:,:data.size]
                root=np.linalg.qr(influence.T,mode="r").T
                def physical(x):
                    den,ti,ratio,speed,proton,helium=profiles(x)
                    return np.stack([den*1e11,ti,ti*ratio,speed,proton,helium])
                grad=np.stack([(physical(fit.x+d)-physical(fit.x-d))/2e-5
                               for d in 1e-5*np.eye(len(fit.x))[free]],axis=-1)
                se=np.linalg.norm(grad@root,axis=-1)
                assert np.isfinite(se).all()
                errors=group.create_group('se')
                errors.attrs['method']='Linearized ACF sampling SE, 36/66 effective long-pulse weight, fixed active bounds, calibration and priors'
                for name,val in zip(['ne_m3','ti_k','te_k','vi_m_s','h_fraction','he_fraction'],se):
                    errors[name]=val
                ne,t,q,v,h,he=params
                for name,val in zip(['ne_m3','ti_k','te_k','vi_m_s','h_fraction','he_fraction'],[ne*1e11,t,t*q,v,h,he]):
                    group[name]=val
                group['long_background']=background
                group['modeled']=model
                group.attrs['strength']=strength
                group.attrs['data_cost']=.5*np.sum(np.einsum('ijk,ik->ij',white,model-data)**2)
                group.attrs['cost']=fit.cost
                print(key,dict(group.attrs))
        return
    other,q,_,_ = solve(sol.x,False)
    null,_,_,_ = solve(sol.x,True,1e-7)
    # Each replicate drops one contiguous block in each of the two recordings.
    full = data
    reps = []
    for ai,bi in zip(aj,bj):
        data = np.vstack([ai,bi])
        _,sample,_,_ = solve(sol.x,True)
        reps.append(sample)
    data = full
    reps = np.array(reps)
    with h5py.File(output,'x') as out:
        out.attrs['doi']='10.5281/zenodo.16780141'
        out.attrs['long_gain_ratio']=np.exp(sol.x[-1])
        out.attrs['cost']=sol.cost
        out.attrs['cost_without_helium']=null.cost
        out['range_km']=r
        out['lag_us']=lag
        for group,params in [('fit',p),('no_offset',q)]:
            ne,t,ratio,v,h,he=params
            for name,y in [('ne_m3',ne*1e11),('ti_k',t),('te_k',t*ratio),('vi_m_s',v),
                           ('h_fraction',h),('he_fraction',he),('no_fraction',(1-h-he)*molecular),
                           ('o_fraction',(1-h-he)*(1-molecular))]:
                out[group+'/'+name]=y
        for key,values in [('h_fraction',reps[:,4]),('he_fraction',reps[:,5]),
                           ('ti_k',reps[:,1]),('te_k',reps[:,1]*reps[:,2]),
                           ('ne_m3',reps[:,0]*1e11),('vi_m_s',reps[:,3])]:
            out['jackknife/'+key] = values
            out['se/'+key] = values.std(0)*np.sqrt(len(values)-1)
        out['long/background']=bg
        for name,x,sl in [('coded',r[:nc],slice(0,nc)),('long',r[li*2],slice(nc,None))]:
            out[name+'/range_km']=x
            out[name+'/measured']=data[sl]
            out[name+'/modeled']=pred[sl]
            out[name+'/covariance']=cov[sl]
        out.attrs['columns']='Real then imaginary ACF, receiver counts squared'


if __name__=='__main__':
    run(*sys.argv[1:])
