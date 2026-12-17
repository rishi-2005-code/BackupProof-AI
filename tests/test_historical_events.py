import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.engine.historical_events import historical_events, replay_event
from backend.engine.simulation import simulate_winter

client = TestClient(app)


def test_event_catalogue():
    events = historical_events()['events']
    assert len(events) == len({e['id'] for e in events}) == 2
    assert all(e['source_url'].startswith('https://') for e in events)


def test_lucknow_observations():
    e = historical_events()['events'][0]
    assert e['date'] == '2024-01-14'
    assert [x['value'] for x in e['observations']] == [50, 25]


def test_delhi_observations():
    e = historical_events()['events'][1]
    assert e['date'] == '2024-11-17'
    assert [x['value'] for x in e['observations']] == [441, 457]


def test_catalogue_not_mutable():
    first = historical_events()
    first['events'][0]['observations'][0]['value'] = -1
    assert historical_events()['events'][0]['observations'][0]['value'] == 50


def test_replay_parity():
    for e in historical_events()['events']:
        r = replay_event(e['id'])
        expected = simulate_winter(e['scenario'])['summary']
        assert all(v == expected[k] for k, v in r['summary'].items())
        assert 0 <= r['summary']['baseline_coverage'] <= 100
        assert 0 <= r['summary']['improved_coverage'] <= 100


def test_no_validation_claim():
    r = replay_event('lucknow_fog_2024')
    assert r['hospital_outcomes_validated'] is False
    assert 'synthetic' in r['data_type']
    assert 'not predictive' in r['limitation']


def test_http_endpoints():
    assert client.get('/api/historical-events').status_code == 200
    r = client.get('/api/historical-events/delhi_pollution_2024')
    assert r.status_code == 200
    assert r.json()['event']['scenario'] == 'air_pollution'


def test_unknown_event():
    with pytest.raises(ValueError):
        replay_event('missing')
    assert client.get('/api/historical-events/missing').status_code == 404
