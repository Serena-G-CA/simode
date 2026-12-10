"""Curated method cards and transparent lexical retrieval.

A recommendation is not evidence that the method is applicable.
"""
import argparse
import json
import re

# domain, name, vocabulary, prerequisites, verification, implementation
ROWS = [
    ("optimization","Linear programming","allocation capacity transportation cost continuous resource","Linear objective and constraints; divisible decisions","Primal/dual residuals and duality gap","lp_certificate"),
    ("optimization","Mixed-integer programming","integer scheduling facility routing binary assignment","Explicit discrete variables and bounds","Feasibility, integrality, solver gap","solver:milp"),
    ("optimization","Quadratic programming","quadratic convex portfolio risk least squares","Positive definite objective for the registered solver","Stationarity and convexity","solver:quadratic"),
    ("optimization","Nonlinear programming","nonlinear polynomial constrained design","Finite bounds and differentiable polynomial expressions","Residuals and multistart; no global certificate","nonlinear"),
    ("optimization","Robust optimization","uncertain demand robust worst case capacity","Justified finite scenario set and shared decisions","All scenarios feasible; primal/dual certificate and nominal cost", "solver:robust_lp"),
    ("optimization","Multiobjective optimization","pareto tradeoff emissions cost multiobjective","Comparable objectives and explicit tradeoffs","Nondominance and sensitivity",None),
    ("statistics","Ordinary least squares","regression continuous response linear prediction","Identifiable design and available predictors","Held-out error and residual diagnostics","solver:ols"),
    ("statistics","Ridge regression","regression multicollinearity shrinkage prediction","Numeric predictors; scaling fit on training data","Validation-only penalty selection","adaptive_search"),
    ("statistics","Huber regression","regression outliers robust heavy tails","Numeric response and informative predictors","Residual sensitivity and held-out loss","adaptive_search"),
    ("statistics","Nearest-neighbor regression","regression local similarity nonlinear prediction","Meaningful feature distances","Scaling and validation-only neighborhood choice","adaptive_search"),
    ("statistics","Compositional feature regression","nonlinear regression interaction symbolic feature discovery","Bounded feature grammar and numeric data","Frozen test split and independent baseline","experiment_tree"),
    ("statistics","Beta-binomial inference","binomial proportion bayesian probability successes trials","Exchangeable Bernoulli trials and justified prior","Posterior mean and prior sensitivity","solver:beta_binomial"),
    ("statistics","Partial identification","latent votes elimination bounds identification uncertainty","Observable constraints and explicit identification assumptions","Feasible set and extremal witnesses","fan_votes"),
    ("statistics","Survival analysis","duration censoring survival reliability hazard","Observed event and censoring indicators","Calibration and censoring assumptions",None),
    ("statistics","Causal inference","causal intervention treatment confounding effect","Defensible identification strategy","Sensitivity to unmeasured confounding",None),
    ("forecasting","Autoregression","time series forecast lag temporal","Regular time order and past observations available","Rolling-origin validation","forecast_search"),
    ("forecasting","Exponential smoothing","time series trend seasonal smoothing","Regular series and plausible seasonal cycle","Rolling-origin baseline comparison",None),
    ("forecasting","State-space modeling","time series latent state kalman tracking","Specified transition and observation models","Innovation diagnostics and forecast calibration",None),
    ("dynamics","Linear differential equations","ode dynamics continuous state differential","Linear time-invariant dynamics and initial state","Matrix exponential comparison","solver:linear_ode"),
    ("dynamics","Polynomial dynamics","nonlinear ode dynamics compartment population epidemic sir logistic conservation","Autonomous polynomial vector field and justified initial states","Tolerance refinement and sampled invariant checks","solver:polynomial_ode"),
    ("dynamics","Battery charge balance","battery smartphone energy discharge power charge","Load, capacity, efficiency and units","Energy conservation and parameter sensitivity","battery"),
    ("dynamics","Compartment models","epidemic population compartment sir flows","Nonnegative states and justified polynomial transition rates","Mass balance and parameter identifiability","solver:polynomial_ode"),
    ("simulation","Monte Carlo integration","random simulation monte carlo pi sampling","Specified sampling distribution","Sampling error and seed reproducibility","solver:monte_carlo_pi"),
    ("simulation","Discrete-event simulation","queue event logistics arrivals service","Event process and resource constraints","Extreme-case tests and repeated seeds",None),
    ("decision","TOPSIS","ranking multicriteria decision weights alternatives","Explicit benefit/cost directions and weights","Rank stability under weight perturbations","decision"),
    ("decision","Scenario analysis","uncertainty sensitivity disruption capacity stress","Plausible parameter ranges","Feasibility and outcome variability","decision"),
    ("networks","Graph shortest path","network graph route shortest distance","Graph and nonnegative edge weights","Path validity and objective recomputation",None),
    ("networks","Network flow","network flow transportation capacity conservation","Directed graph with capacities and supplies","Flow conservation and capacity residuals",None),
    ("verification","Polynomial identity check","proof symbolic polynomial identity exact algebra","Rational polynomial representation","Exact coefficient comparison","reasoning"),
    ("verification","Counterexample search","conjecture inequality counterexample finite grid","Explicit bounded domain","Witness check; failure to find is inconclusive","reasoning"),
    ("logistics","Lunar transport scenarios","moon lunar elevator rocket transport emissions deadline","Assumed throughput, costs and disruption rates","Capacity and deadline feasibility","lunar"),
]

ALIASES = {"鲁棒优化":"robust optimization uncertain", "最坏情况":"worst case", "不确定性":"uncertain",
           "微分方程":"ode dynamics", "传染病":"epidemic compartment", "种群":"population",
           "非线性":"nonlinear", "守恒":"conservation", "预测":"forecast", "时间序列":"time series",
           "资源分配":"allocation capacity", "整数规划":"integer scheduling", "网络流":"network flow",
           "灵敏度":"sensitivity", "回归":"regression", "贝叶斯":"bayesian", "仿真":"simulation"}

def retrieve(brief, limit=6):
    if not isinstance(brief, str) or not brief.strip() or len(brief)>100000:
        raise ValueError("Expected nonempty brief of at most 100000 characters")
    if type(limit) is not int or not 1<=limit<=len(ROWS):
        raise ValueError("Invalid retrieval limit")
    expanded = brief + " " + " ".join(v for k,v in ALIASES.items() if k in brief)
    query=set(re.findall(r"[a-z0-9]+",expanded.lower()))
    results=[]
    for domain,name,tags,requires,check,implementation in ROWS:
        words=set(re.findall(r"[a-z0-9]+",name.lower()+" "+tags))
        matches=sorted(query & words)
        if matches:
            results.append(dict(domain=domain,name=name,matched=matches,score=len(matches),
                                prerequisites=requires,verification=check,implementation=implementation,
                                status="registered_component" if implementation else "guidance_only"))
    return sorted(results,key=lambda r:(-r["score"],r["domain"],r["name"]))[:limit]

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("brief"); p.add_argument("--limit",type=int,default=6)
    a=p.parse_args()
    print(json.dumps(retrieve(a.brief,a.limit),indent=2))
