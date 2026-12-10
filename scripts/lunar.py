"""MCM 2026 B: transparent continuous-flow logistics scenario model."""
import math

def analyze(mass_tonnes, population, elevator_capacity, rocket_launches_per_year,
            rocket_payload, elevator_cost_per_tonne, rocket_cost_per_tonne,
            elevator_emissions_per_tonne, rocket_emissions_per_tonne,
            water_liters_per_person_day, recovery_fraction, elevator_availability=1.,
            rocket_success=1.):
    vals=list(locals().values())
    if not all(math.isfinite(v) and v>=0 for v in vals):
        raise ValueError("Expected finite nonnegative parameters")
    if min(mass_tonnes,population,elevator_capacity,rocket_launches_per_year,rocket_payload)<=0:
        raise ValueError("Positive mass, population and nominal capacity required")
    if not all(0<=v<=1 for v in (recovery_fraction,elevator_availability,rocket_success)):
        raise ValueError("Invalid fractions")
    water=population*water_liters_per_person_day*365*(1-recovery_fraction)/1000
    def scenarios(a,b):
        rates=[elevator_capacity*a,rocket_launches_per_year*rocket_payload*b]
        out={}
        for name,enabled in (("elevator",(1,0)),("rocket",(0,1)),("hybrid",(1,1))):
            er,rr=[r*e for r,e in zip(rates,enabled)]
            throughput=er+rr
            if throughput<=0:
                out[name]=dict(status="infeasible")
                continue
            ef=er/throughput; rf=rr/throughput
            unit_cost=ef*elevator_cost_per_tonne+rf*rocket_cost_per_tonne
            unit_emissions=ef*elevator_emissions_per_tonne+rf*rocket_emissions_per_tonne
            out[name]=dict(status="feasible",years=mass_tonnes/throughput,cost=mass_tonnes*unit_cost,
                           emissions=mass_tonnes*unit_emissions,annual_water_tonnes=water,
                           water_delivery_years=water/throughput,water_cost=water*unit_cost,
                           elevator_share=ef,rocket_share=rf)
        return out
    return dict(nominal=scenarios(1,1),disrupted=scenarios(elevator_availability,rocket_success),
                scope="Continuous average-flow model, full-rate hybrid; no discrete launches, site selection, scheduling or empirical cost calibration. Elevator capacity is aggregate effective delivery capacity including the second leg. Costs and emissions per delivered tonne are assumptions.")
