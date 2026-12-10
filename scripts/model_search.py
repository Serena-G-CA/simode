"""Budgeted, validation-only model search for numeric regression."""
import numpy as np
from scipy.linalg import lstsq

def search(X,y,train,validation,seed=42):
    X,y=np.asarray(X,dtype=float),np.asarray(y,dtype=float)
    if X.ndim!=2 or y.shape!=(len(X),) or not np.isfinite(X).all() or not np.isfinite(y).all():
        raise ValueError("Expected finite numeric matrix and target")
    if type(train)!=int or type(validation)!=int:
        raise ValueError("Integer split sizes required")
    if min(train,validation,len(y)-train-validation)<2 or X.shape[1]<1 or X.shape[1]>100:
        raise ValueError("Invalid split or feature count")
    def fit_predict(a,b,c,kind,alpha):
        mu=a.mean(axis=0); sd=a.std(axis=0); sd[sd==0]=1
        a,c=(a-mu)/sd,(c-mu)/sd
        if kind=="mean": return np.full(len(c),b.mean())
        if kind=="quadratic":
            a,c=np.column_stack((a,a*a)),np.column_stack((c,c*c))
        a,c=np.column_stack((np.ones(len(a)),a)),np.column_stack((np.ones(len(c)),c))
        penalty=np.eye(a.shape[1])*np.sqrt(alpha); penalty[0,0]=0
        coef=lstsq(np.vstack((a,penalty)),np.r_[b,np.zeros(a.shape[1])])[0]
        return c@coef
    candidates=[("mean",0),("linear",0),("linear",0.1),("linear",10),("quadratic",0.1),("quadratic",10)]
    scores=[]
    for kind,alpha in candidates:
        p=fit_predict(X[:train],y[:train],X[train:train+validation],kind,alpha)
        score=float(np.mean(abs(p-y[train:train+validation])))
        if not np.isfinite(score): raise ValueError("Nonfinite validation loss")
        scores.append(score)
    winner=int(np.argmin(scores)); k,a=candidates[winner]; cut=train+validation
    p=fit_predict(X[:cut],y[:cut],X[cut:],k,a)
    baseline=fit_predict(X[:cut],y[:cut],X[cut:],"mean",0)
    errors=abs(p-y[cut:]); base=abs(baseline-y[cut:])
    if not np.isfinite(errors).all() or not np.isfinite(base).all():
        raise ValueError("Nonfinite test loss")
    # Moving-block bootstrap of paired losses, conditional on the frozen fitted models.
    rng=np.random.default_rng(seed); n=len(errors); block=max(1,int(np.sqrt(n)))
    dif=errors-base; means=[]
    for _ in range(500):
        idx=(rng.integers(0,n,size=(n+block-1)//block)[:,None]+np.arange(block))%n
        means.append(float(dif[idx.ravel()[:n]].mean()))
    return dict(selected=k,alpha=a,validation=[dict(model=m,alpha=t,mae=s) for (m,t),s in zip(candidates,scores)],
                test_mae=float(errors.mean()),baseline_mae=float(base.mean()),paired_delta_interval=np.quantile(means,[.025,.975]).tolist(),
                predictions=p.tolist(),actual=y[cut:].tolist(),baseline_predictions=baseline.tolist(),split=[train,validation,n],scope="Chronological holdout; assumes predictors available at prediction time. Bootstrap is exploratory.")
