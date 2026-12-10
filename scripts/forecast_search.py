"""Frozen multi-horizon rolling-origin forecasts with validation-only selection."""
import numpy as np

def evaluate(values,train,validation,horizons=(1,3,6),lags=(2,4,8)):
    y=np.asarray(values,float)
    if y.ndim!=1 or not np.isfinite(y).all(): raise ValueError("Expected finite series")
    if not horizons or not lags or any(type(v)!=int or v<1 for v in (*horizons,*lags)):
        raise ValueError("Positive integer horizons and lags required")
    if len(set(horizons))!=len(horizons) or len(set(lags))!=len(lags): raise ValueError("Duplicate candidates")
    if type(train)!=int or type(validation)!=int:
        raise ValueError("Integer split sizes required")
    if train<2*max(lags)+2 or validation<max(horizons)+1 or len(y)-train-validation<max(horizons)+1:
        raise ValueError("Insufficient observations for frozen splits")
    def predict(history,h,lag):
        if lag==0: return float(history[-1])
        # Direct h-step model: every training target precedes the forecast origin.
        if len(history)<2*lag+h:
            return float(history[-1])
        w=np.lib.stride_tricks.sliding_window_view(history,lag+h)
        X=np.column_stack((np.ones(len(w)),w[:,:lag]))
        if len(w)<lag+1: return float(history[-1])
        coef=np.linalg.lstsq(X,w[:,-1],rcond=None)[0]
        prediction=float(np.r_[1,history[-lag:]]@coef)
        if not np.isfinite(prediction): raise ValueError("Nonfinite forecast")
        return prediction
    cut=train+validation; results={}
    for h in horizons:
        def predictions(start,end,lag):
            origins=list(range(start,end-h+1))
            return origins,np.array([predict(y[:i],h,lag) for i in origins])
        scores={}
        for lag in (0,*lags):
            o,p=predictions(train,cut,lag)
            scores[lag]=float(np.mean(abs(p-y[np.array(o)+h-1])))
        best=min(scores,key=scores.get)
        o,p=predictions(cut,len(y),best); _,b=predictions(cut,len(y),0)
        actual=y[np.array(o)+h-1]
        results[str(h)]=dict(selected_lag=best,validation_mae={str(k):v for k,v in scores.items()},
            test_mae=float(np.mean(abs(p-actual))),baseline_mae=float(np.mean(abs(b-actual))),
            origins=o,actual=actual.tolist(),predictions=p.tolist(),baseline_predictions=b.tolist())
    return dict(horizons=results,split=[train,validation,len(y)-cut],
        scope="Rolling origins; actual observations before each origin are available; no test-based selection.")
