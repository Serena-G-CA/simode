"""Bounded validation-only regression search with a separate calibration split."""
import math
import numpy as np
from scipy.linalg import lstsq
from scipy.spatial.distance import cdist

CANDIDATES = (
    ("mean", 0), ("linear", 0), ("linear", .1), ("linear", 10),
    ("quadratic", .1), ("quadratic", 10), ("interaction", 1),
    ("huber", .1), ("knn", 3), ("knn", 7),
)

def _predict(X, y, T, family, parameter):
    if family == "mean":
        return np.full(len(T), y.mean())
    center = np.nanmedian(X, axis=0)
    if not np.isfinite(center).all():
        raise ValueError("All-missing training feature")
    X = np.where(np.isnan(X), center, X)
    T = np.where(np.isnan(T), center, T)
    scale = X.std(axis=0)
    scale[scale == 0] = 1
    X, T = (X-center)/scale, (T-center)/scale
    if not np.isfinite(X).all() or not np.isfinite(T).all():
        raise ValueError("Nonfinite standardized features")
    if family == "knn":
        k = min(int(parameter), len(X))
        batches = []
        for start in range(0, len(T), 128):
            distances = cdist(T[start:start+128], X, metric="sqeuclidean")
            if not np.isfinite(distances).all():
                raise ValueError("Nonfinite distances")
            neighbors = np.argsort(distances, axis=1, kind="stable")[:, :k]
            batches.extend(y[neighbors].mean(axis=1))
        return np.asarray(batches)
    def design(a):
        columns = [np.ones(len(a)), *a.T]
        if family in ("quadratic", "interaction"):
            columns.extend((a*a).T)
        if family == "interaction":
            if a.shape[1] > 12:
                raise ValueError("Interaction model limited to 12 features")
            columns.extend(a[:,i]*a[:,j] for i in range(a.shape[1]) for j in range(i+1,a.shape[1]))
        return np.column_stack(columns)
    A, B = design(X), design(T)
    if not np.isfinite(A).all() or not np.isfinite(B).all():
        raise ValueError("Nonfinite design")
    penalty = np.eye(A.shape[1])*math.sqrt(parameter)
    penalty[0,0] = 0
    def fit(weights):
        w = np.sqrt(weights)
        return lstsq(np.vstack((A*w[:,None], penalty)), np.r_[y*w, np.zeros(A.shape[1])])[0]
    coef = fit(np.ones(len(y)))
    if family == "huber":
        for _ in range(20):
            residual = y-A@coef
            sigma = 1.4826*np.median(abs(residual-np.median(residual)))
            if sigma <= 1e-12:
                break
            weights = np.minimum(1., 1.345*sigma/np.maximum(abs(residual),1e-12))
            update = fit(weights)
            if np.linalg.norm(update-coef) <= 1e-8*(1+np.linalg.norm(coef)):
                coef = update
                break
            coef = update
    return B@coef

def calibrated_results(calibration_prediction, calibration_actual, prediction, actual, baseline, coverage):
    """Shared residual interval and held-out reporting; call only after selection."""
    residual = abs(calibration_prediction-calibration_actual)
    rank = math.ceil((len(residual)+1)*coverage)
    if not 1<=rank<=len(residual):
        raise ValueError("Invalid calibration coverage")
    radius = float(np.sort(residual)[rank-1])
    lower, upper = prediction-radius, prediction+radius
    with np.errstate(over="raise", invalid="raise"):
        errors, base = abs(prediction-actual), abs(baseline-actual)
        if not np.isfinite(np.r_[radius,lower,upper,errors,base]).all():
            raise ValueError("Nonfinite interval or loss")
        mae, base_mae = float(errors.mean()), float(base.mean())
    if not math.isfinite(mae) or not math.isfinite(base_mae):
        raise ValueError("Nonfinite loss")
    return dict(test_mae=mae,baseline_mae=base_mae,predictions=prediction.tolist(),
        actual=actual.tolist(),baseline_predictions=baseline.tolist(),lower=lower.tolist(),
        upper=upper.tolist(),interval_radius=radius,nominal_coverage=coverage,
        observed_coverage=float(np.mean((actual>=lower)&(actual<=upper))))


def search(X, y, train, validation, calibration, mode="chronological", seed=42, coverage=.9):
    X, y = np.asarray(X,float), np.asarray(y,float)
    if X.ndim != 2 or y.shape != (len(X),) or not 1 <= X.shape[1] <= 40 or len(y)>5000:
        raise ValueError("Expected aligned numeric data, at most 5000 rows and 40 features")
    if np.isinf(X).any() or not np.isfinite(y).all():
        raise ValueError("Nonfinite input")
    if any(type(n) != int for n in (train, validation, calibration)) or min(train,validation,calibration,len(y)-train-validation-calibration)<2:
        raise ValueError("Four nonempty integer splits of at least two rows required")
    if mode not in ("chronological","iid") or not 0<coverage<1:
        raise ValueError("Invalid mode or coverage")
    if math.ceil((calibration+1)*coverage)>calibration:
        raise ValueError("Calibration sample too small for requested coverage")
    idx = np.arange(len(y))
    if mode == "iid":
        np.random.default_rng(seed).shuffle(idx)
    a,b,c = train,train+validation,train+validation+calibration
    tr,va,ca,te = idx[:a],idx[a:b],idx[b:c],idx[c:]
    records = []
    def checked(fit, pred, family, parameter):
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            p = _predict(X[fit],y[fit],X[pred],family,parameter)
            if not np.isfinite(p).all():
                raise ValueError("Nonfinite predictions")
            return p
    for family,parameter in CANDIDATES:
        try:
            p = checked(tr,va,family,parameter)
            score = float(np.mean(abs(p-y[va])))
            if not np.isfinite(score):
                raise ValueError("Nonfinite validation MAE")
            records.append(dict(model=family,alpha=parameter,mae=score,status="ok"))
        except (ValueError,ArithmeticError,np.linalg.LinAlgError) as exc:
            records.append(dict(model=family,alpha=parameter,mae=None,status="failed",reason=str(exc)))
    valid = sorted((r for r in records if r["status"]=="ok"),key=lambda r:r["mae"])
    if not valid:
        raise ValueError("All candidates failed")
    winner = valid[0]
    fit = idx[:b]
    # Selection is frozen before calibration or test outcomes are accessed.
    pc = checked(fit,ca,winner["model"],winner["alpha"])
    p = checked(fit,te,winner["model"],winner["alpha"])
    baseline = checked(fit,te,"mean",0)
    return dict(selected=winner["model"],alpha=winner["alpha"],validation=records,
        **calibrated_results(pc,y[ca],p,y[te],baseline,coverage),
        split_indices=dict(train=tr.tolist(),validation=va.tolist(),calibration=ca.tolist(),test=te.tolist()),
        mode=mode,seed=seed,scope=("Marginal split-conformal coverage requires exchangeability"
        if mode=="iid" else "Chronological residual intervals are descriptive; no distribution-free coverage guarantee"))
