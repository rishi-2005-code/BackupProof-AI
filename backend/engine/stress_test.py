"""Synthetic winter tabletop exercises; no live infrastructure interaction."""
from itertools import combinations
from fractions import Fraction
from backend.engine.optimizer import ACTIONS, SCALE, inputs, optimize_budget
from backend.engine.simulation import SCENARIOS

STRESSES = {
    'seasonal': ('Reference winter scenario', 100, 100),
    'demand_surge': ('Seasonal appointment demand +20%', 120, 100),
    'availability_loss': ('Service availability -20%', 100, 80),
    'compound': ('Combined demand and availability pressure', 120, 80),
}


def stress_matrix(scenario, action_ids):
    demand, base, extra = inputs(scenario)
    chosen = set(action_ids)
    if not chosen <= {a['id'] for a in ACTIONS}:
        raise ValueError('Unknown action')
    ix = [i for i,a in enumerate(ACTIONS) if a['id'] in chosen]
    rows = []
    for key, (label, surge, availability) in STRESSES.items():
        requested = [Fraction(d * surge, 100) for d in demand]
        capacity = [Fraction((base[d]+sum(extra[i][d] for i in ix))*availability, 100) for d in range(3)]
        served = sum(min(r,c) for r,c in zip(requested,capacity))
        total = sum(requested)
        rows.append((key, label, served, total))
    return rows


def coverage(row):
    return row[2] / row[3] if row[3] else Fraction(0)


def public_rows(rows):
    return [{'id': r[0], 'label': r[1], 'coverage': round(float(coverage(r)*100),2),
             'requested_slots': round(float(r[3]/SCALE),2),
             'covered_slots': round(float(r[2]/SCALE),2)} for r in rows]


def red_assessment(scenario, action_ids=()):
    rows = stress_matrix(scenario, action_ids)
    worst = min(rows, key=coverage)
    return {'cases': public_rows(rows), 'worst_case': worst[0],
            'worst_coverage': round(float(coverage(worst)*100),2)}


def blue_assessment(scenario='cold_fog', budget_inr=200000, prep_days=14):
    if scenario not in SCENARIOS or type(budget_inr) is not int or not 0 <= budget_inr <= 2000000 or type(prep_days) is not int or not 0 <= prep_days <= 90:
        raise ValueError('Invalid planning constraints')
    nominal = optimize_budget(scenario, budget_inr, prep_days)
    eligible = [a for a in ACTIONS if a['lead_days'] <= prep_days]
    candidates = []
    for n in range(len(eligible)+1):
        for subset in combinations(eligible,n):
            cost = sum(a['cost_inr'] for a in subset)
            if cost > budget_inr:
                continue
            ids = [a['id'] for a in subset]
            rows = stress_matrix(scenario, ids)
            # Maximize worst-case coverage, then reference coverage, then minimize cost.
            objective = (min(map(coverage, rows)), coverage(rows[0]), -cost)
            candidates.append((objective, subset, rows, cost))
    objective, actions, rows, cost = max(candidates, key=lambda x:x[0])
    original = stress_matrix(scenario, [])
    nominal_rows = stress_matrix(scenario, [a['id'] for a in nominal['selected_actions']])
    return {'scenario': scenario, 'budget_inr': budget_inr, 'prep_days': prep_days,
            'spent_inr': cost, 'remaining_budget_inr': budget_inr-cost,
            'selected_actions': list(actions), 'feasible_plans_evaluated': len(candidates),
            'baseline': red_assessment(scenario),
            'nominal_plan': {'selected_actions': nominal['selected_actions'], 'cases': public_rows(nominal_rows), 'worst_coverage': round(float(min(map(coverage,nominal_rows))*100),2)},
            'robust_plan': {'cases': public_rows(rows), 'worst_coverage': round(float(objective[0]*100),2)},
            'worst_case_gain_pp': round(float((objective[0]-min(map(coverage,original)))*100),2),
            'method': 'Exact enumeration of feasible catalogue subsets; maximin coverage, then reference coverage, then minimum spend',
            'data_type': 'synthetic', 'limitation': 'Illustrative appointment capacity only. Common availability losses and demand multipliers are not calibrated probabilities. Not a clinical or hospital safety assessment.'}
