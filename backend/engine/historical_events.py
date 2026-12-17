"""Curated historical hazard evidence; not hospital-outcome validation."""
from copy import deepcopy
from backend.engine.simulation import simulate_winter

EVENTS = {
    'lucknow_fog_2024': {
        'id': 'lucknow_fog_2024', 'city': 'Lucknow', 'date': '2024-01-14',
        'label': 'Very dense winter fog', 'scenario': 'cold_fog',
        'observations': [
            {'label': 'Visibility at 05:30 IST', 'value': 50, 'unit': 'm'},
            {'label': 'Visibility at 08:30 IST', 'value': 25, 'unit': 'm'},
        ],
        'source': 'India Meteorological Department, 14 Jan 2024, Annexure I, page 3',
        'source_url': 'https://internal.imd.gov.in/press_release/20240114_pr_2751.pdf#page=3',
        'relevance': 'Documented low visibility motivates testing transport and staffing dependencies.'
    },
    'delhi_pollution_2024': {
        'id': 'delhi_pollution_2024', 'city': 'Delhi', 'date': '2024-11-17',
        'label': 'Severe seasonal air pollution', 'scenario': 'air_pollution',
        'observations': [
            {'label': 'Reported AQI at 16:00 IST', 'value': 441, 'unit': 'CPCB AQI'},
            {'label': 'Reported AQI at 19:00 IST', 'value': 457, 'unit': 'CPCB AQI'},
        ],
        'source': 'Press Information Bureau / CAQM, 17 Nov 2024, release 2074114',
        'source_url': 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2074114&lang=2&reg=48',
        'relevance': 'Stage IV restrictions began the next morning; the event motivates a seasonal demand and continuity exercise.'
    },
}
LIMITATION = ('Historical hazard observations are sourced. The 72-hour simulation uses existing synthetic '
              'hospital assumptions; no weather-to-demand calibration or observed hospital outcome data '
              'is available. This is scenario replay, not predictive or clinical validation.')


def historical_events():
    return {'events': deepcopy(list(EVENTS.values())), 'limitation': LIMITATION}


def replay_event(event_id):
    if event_id not in EVENTS:
        raise ValueError('Unknown historical event')
    event = deepcopy(EVENTS[event_id])
    result = simulate_winter(event['scenario'])
    summary = result['summary']
    return {'event': event, 'data_type': 'historical_context_synthetic_simulation',
            'duration_hours': 72, 'hospital_outcomes_validated': False,
            'summary': {key: summary[key] for key in (
                'total_demand', 'baseline_covered', 'improved_covered',
                'baseline_coverage', 'improved_coverage', 'additional_slots_covered')},
            'limitation': LIMITATION}
