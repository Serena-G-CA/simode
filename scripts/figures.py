"""Deterministic vector plots from audited numerical artifacts."""
from pathlib import Path
import numpy as np
from matplotlib.figure import Figure

def prediction_figure(result,destination):
    destination=Path(destination)
    y=np.asarray(result["actual"],float)
    p=np.asarray(result["predictions"],float)
    b=np.asarray(result["baseline_predictions"],float)
    if y.ndim!=1 or not len(y) or y.shape!=p.shape or y.shape!=b.shape or not np.isfinite([y,p,b]).all():
        raise ValueError("Invalid prediction artifact")
    fig=Figure(figsize=(7,3.1),layout="constrained")
    ax=fig.subplots()
    if "lower" in result and "upper" in result:
        lo,hi=np.asarray(result["lower"],float),np.asarray(result["upper"],float)
        if lo.shape!=y.shape or hi.shape!=y.shape or not np.isfinite([lo,hi]).all() or np.any(lo>hi):
            raise ValueError("Invalid prediction interval")
        ax.fill_between(np.arange(len(y)),lo,hi,color="#326B87",alpha=.15,label="Prediction interval")
    ax.plot(y,label="Observed",color="#333333",lw=1.5)
    ax.plot(p,label="Selected",color="#326B87",lw=1.4)
    ax.plot(b,label="Baseline",color="#B47F4E",lw=1.1,ls="--")
    ax.set(xlabel="Held-out observation",ylabel="Target")
    ax.spines[["top","right"]].set_visible(False)
    ax.legend(frameon=False,ncol=3,fontsize=8)
    fig.savefig(destination)
    return destination
