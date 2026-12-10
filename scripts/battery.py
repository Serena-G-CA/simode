"""Piecewise-constant energy balance, inspired by MCM 2026 Problem A."""
import math

def simulate(capacity_wh, segments, initial_soc=1., health=1., efficiency=1.):
    scalars=(capacity_wh,initial_soc,health,efficiency)
    if not all(math.isfinite(v) for v in scalars) or not (capacity_wh>0 and 0<initial_soc<=1 and 0<health<=1 and 0<efficiency<=1):
        raise ValueError("Invalid capacity, charge, health or efficiency")
    if not isinstance(segments,list) or not 1<=len(segments)<=10000:
        raise ValueError("Expected 1–10000 load segments")
    loads=[]
    for row in segments:
        duration,power=float(row["hours"]),float(row["power_w"])
        if not math.isfinite(duration) or not math.isfinite(power) or duration<=0 or power<0:
            raise ValueError("Invalid load segment")
        loads.append((duration,power))
    capacity=capacity_wh*health
    if not math.isfinite(capacity) or capacity<=0: raise ValueError("Invalid effective capacity")
    initial=capacity*initial_soc
    energy=initial; elapsed=0.; trace=[dict(hours=0.,soc=initial_soc)]
    for duration,power in loads:
        drain=power/efficiency
        until_empty=energy/drain if drain>0 else math.inf
        active=min(duration,until_empty)
        elapsed+=active
        energy=0. if until_empty<=duration else max(0.,energy-drain*active)
        trace.append(dict(hours=elapsed,soc=energy/capacity))
        if energy==0:
            break
    consumed=initial-energy
    if not all(math.isfinite(v) for v in (elapsed,consumed,energy)):
        raise ValueError("Nonfinite energy balance")
    return dict(depleted=energy==0,time_to_empty_hours=elapsed if energy==0 else None,
                observed_hours=elapsed,remaining_soc=energy/capacity,energy_used_wh=consumed,trace=trace)

def analyze(capacity_wh,segments,initial_soc=1.,health=1.,efficiency=1.):
    base=simulate(capacity_wh,segments,initial_soc,health,efficiency)
    scenarios=[]
    for factor in (.8,.9,1.,1.1,1.2):
        result=simulate(capacity_wh*factor,segments,initial_soc,health,efficiency)
        scenarios.append(dict(capacity_multiplier=factor,time_to_empty_hours=result["time_to_empty_hours"],remaining_soc=result["remaining_soc"]))
    for factor in (.8,1.2):
        result=simulate(capacity_wh,[dict(hours=x["hours"],power_w=x["power_w"]*factor) for x in segments],initial_soc,health,efficiency)
        scenarios.append(dict(load_multiplier=factor,time_to_empty_hours=result["time_to_empty_hours"],remaining_soc=result["remaining_soc"]))
    return dict(**base,sensitivity=scenarios,scope="Illustrative piecewise energy model; no empirical calibration, temperature dynamics or measured smartphone validation. Null depletion time means right-censored by load schedule.")
