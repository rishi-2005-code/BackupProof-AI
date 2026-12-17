"""Convert synthetic appointment capacity into operational impact proxies."""
from backend.engine.stress_test import blue_assessment, STRESSES
from backend.engine.simulation import SCENARIOS


def patient_impact(scenario='cold_fog', budget_inr=200000, prep_days=14,
                   stress='seasonal', slot_minutes=30):
    if scenario not in SCENARIOS or stress not in STRESSES:
        raise ValueError('Unknown scenario or stress')
    if type(slot_minutes) is not int or not 15 <= slot_minutes <= 120:
        raise ValueError('Appointment duration must be 15–120 minutes')
    assessment = blue_assessment(scenario, budget_inr, prep_days)
    rows = {name: next(r for r in assessment[name]['cases'] if r['id'] == stress)
            for name in ('baseline', 'nominal_plan', 'robust_plan')}
    demand = rows['baseline']['requested_slots']
    base = rows['baseline']['covered_slots']
    def metrics(row):
        covered = row['covered_slots']
        return {'covered_slots': covered, 'uncovered_slots': round(demand-covered, 2),
                'coverage_percent': row['coverage'],
                'appointment_hours': round(covered*slot_minutes/60, 2)}
    gain = round(rows['robust_plan']['covered_slots']-base, 2)
    spend = assessment['spent_inr']
    return {'scenario': scenario, 'city': SCENARIOS[scenario]['city'],
            'stress': stress, 'stress_label': rows['baseline']['label'],
            'duration_hours': 72, 'slot_minutes': slot_minutes,
            'budget_inr': budget_inr, 'prep_days': prep_days,
            'spent_inr': spend, 'remaining_budget_inr': assessment['remaining_budget_inr'],
            'requested_slots': demand, 'baseline': metrics(rows['baseline']),
            'nominal_plan': metrics(rows['nominal_plan']),
            'robust_plan': metrics(rows['robust_plan']),
            'additional_covered_slots': gain,
            'additional_appointment_hours': round(gain*slot_minutes/60, 2),
            'shortfall_reduction_percent': round(gain/(demand-base)*100, 2) if demand>base else None,
            'cost_per_additional_slot_inr': round(spend/gain, 2) if gain>0 else None,
            'selected_actions': assessment['selected_actions'], 'data_type': 'synthetic',
            'limitation': 'Appointment-hours are covered slots multiplied by an assumed average appointment duration. They are not measured patient-hours, unique patients, waiting-time reductions, lives saved or clinical outcomes. Costs and disruptions are illustrative; cost per additional slot assigns the full preparation cost to this 72-hour scenario.'}
