import argparse, hashlib, json
from pathlib import Path
import numpy as np
from scipy.optimize import linprog

def array(x):
    a=np.asarray(x,dtype=float)
    if not np.all(np.isfinite(a)): raise ValueError('Nonfinite input')
    return a

def solve(p):
    kind=p['kind']
    if kind=='lp':
        c=array(p['c']); A=array(p['A_ub']); b=array(p['b_ub'])
        bounds=p.get('bounds',[(0,None)]*len(c))
        sense = p.get('sense', 'min')
        if sense not in ('min', 'max'):
            raise ValueError("LP sense must be min or max")
        solver_cost = -c if sense == 'max' else c
        r=linprog(solver_cost,A_ub=A,b_ub=b,bounds=bounds,method='highs')
        out={'status':str(r.message),'success':bool(r.success)}
        if r.success:
            residual=max(0.,float(np.max(A@r.x-b,initial=0)))
            for x,(lo,hi) in zip(r.x,bounds):
                residual=max(residual,0 if lo is None else lo-x,0 if hi is None else x-hi)
            out.update(x=r.x.tolist(),objective=float(c@r.x),max_violation=float(residual),verified=bool(residual<=1e-7))
        if 'rhs_scenarios' in p:
            scenarios = p['rhs_scenarios']
            if not isinstance(scenarios, dict):
                raise ValueError("rhs_scenarios must map scenario names to replacement bounds")
            base = {key: value for key, value in p.items() if key != 'rhs_scenarios'}
            out['scenarios'] = {}
            for name, rhs in scenarios.items():
                scenario = solve(dict(base, b_ub=rhs))
                if out.get('verified') and scenario.get('verified'):
                    scenario['objective_change'] = scenario['objective'] - out['objective']
                out['scenarios'][name] = scenario
        return out
    if kind=='ols':
        X=array(p['X']); y=array(p['y']); T=array(p['X_test']); z=array(p['y_test'])
        if X.ndim!=2 or T.ndim!=2 or y.ndim!=1 or z.ndim!=1 or len(X)!=len(y) or len(T)!=len(z) or not len(X) or not len(T) or X.shape[1]!=T.shape[1]: raise ValueError('Invalid regression shapes')
        D=np.column_stack((np.ones(len(X)),X)); E=np.column_stack((np.ones(len(T)),T))
        coef,_,rank,_=np.linalg.lstsq(D,y,rcond=None); pred=E@coef
        return {'coefficients':coef.tolist(),'rank':int(rank),'full_rank':bool(rank==D.shape[1]),'test_rmse':float(np.sqrt(np.mean((pred-z)**2))),'baseline_rmse':float(np.sqrt(np.mean((y.mean()-z)**2))),'predictions':pred.tolist()}
    if kind=='topsis':
        X=array(p['matrix']); w=array(p['weights']); directions=p['directions']
        if X.ndim!=2 or X.shape[0]<2 or w.shape!=(X.shape[1],) or len(directions)!=len(w) or np.any(w<0) or w.sum()<=0 or any(d not in ('benefit','cost') for d in directions): raise ValueError('Invalid ranking specification')
        norm=np.linalg.norm(X,axis=0); V=X/np.where(norm==0,1,norm)*(w/w.sum())
        benefit=np.array([d=='benefit' for d in directions]); best=np.where(benefit,V.max(0),V.min(0)); worst=np.where(benefit,V.min(0),V.max(0))
        a=np.linalg.norm(V-best,axis=1); b=np.linalg.norm(V-worst,axis=1); scores=np.divide(b,a+b,out=np.full_like(b,.5),where=a+b>0)
        return {'scores':scores.tolist(),'order_zero_based':np.argsort(-scores,kind='stable').tolist()}
    raise ValueError('Unsupported kind')

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('input'); ap.add_argument('output'); args=ap.parse_args(); src=Path(args.input); dst=Path(args.output)
    if src.resolve()==dst.resolve(): raise ValueError('Output must differ from input')
    raw=src.read_bytes(); result=solve(json.loads(raw)); result['input_sha256']=hashlib.sha256(raw).hexdigest(); dst.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
if __name__=='__main__': main()
