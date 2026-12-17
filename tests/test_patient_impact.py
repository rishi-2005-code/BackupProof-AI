import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.engine.patient_impact import patient_impact
from backend.engine.stress_test import STRESSES, blue_assessment
from backend.engine.simulation import SCENARIOS

client = TestClient(app)


def test_impact_reference():
    r = patient_impact()
    assert r['requested_slots'] == 292
    assert r['baseline']['covered_slots'] == 135
    assert r['robust_plan']['covered_slots'] == 257.75
    assert r['additional_covered_slots'] == 122.75


def test_hours_conversion():
    r = patient_impact(slot_minutes=60)
    assert r['additional_appointment_hours'] == r['additional_covered_slots']
    assert r['baseline']['appointment_hours'] == r['baseline']['covered_slots']


def test_cost_per_slot():
    r = patient_impact()
    assert r['cost_per_additional_slot_inr'] == round(r['spent_inr']/r['additional_covered_slots'], 2)


def test_no_preparation():
    r = patient_impact(prep_days=0)
    assert r['additional_covered_slots'] == 0
    assert r['additional_appointment_hours'] == 0
    assert r['cost_per_additional_slot_inr'] is None


def test_compound_matches_tabletop():
    r = patient_impact(stress='compound')
    a = blue_assessment()
    assert r['robust_plan']['coverage_percent'] == a['robust_plan']['worst_coverage']
    assert r['baseline']['coverage_percent'] == a['baseline']['worst_coverage']


def test_all_scenario_bounds():
    for scenario in SCENARIOS:
        for stress in STRESSES:
            r = patient_impact(scenario=scenario, stress=stress)
            assert r['spent_inr'] <= r['budget_inr']
            for name in ('baseline','nominal_plan','robust_plan'):
                row = r[name]
                assert 0 <= row['covered_slots'] <= r['requested_slots']
                assert row['covered_slots'] + row['uncovered_slots'] == pytest.approx(r['requested_slots'])
            assert r['additional_covered_slots'] >= 0


def test_impact_api():
    r = client.get('/api/patient-impact?slot_minutes=45&stress=compound')
    assert r.status_code == 200
    assert r.json()['slot_minutes'] == 45
    assert r.json()['data_type'] == 'synthetic'


def test_invalid_inputs():
    for q in ('slot_minutes=0','slot_minutes=121','stress=bad','scenario=bad','budget_inr=-1','prep_days=91'):
        assert client.get('/api/patient-impact?'+q).status_code == 422
