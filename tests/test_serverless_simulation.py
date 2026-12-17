import json
import pytest
from backend.engine.simulation import SCENARIOS, simulate_winter
from infrastructure.serverless.handler import lambda_handler


def test_lambda_default():
    response = lambda_handler({}, None)
    assert response['statusCode'] == 200
    body = json.loads(response['body'])
    assert body['scenario'] == 'cold_fog'
    assert body['data_type'] == 'synthetic'
    assert body['duration_hours'] == 72


@pytest.mark.parametrize('scenario', list(SCENARIOS))
def test_lambda_simulation_parity(scenario):
    response = lambda_handler({'queryStringParameters': {'scenario': scenario}}, None)
    assert response['statusCode'] == 200
    assert json.loads(response['body'])['summary'] == simulate_winter(scenario)['summary']


def test_invalid_scenario():
    assert lambda_handler({'queryStringParameters': {'scenario': 'invalid'}}, None)['statusCode'] == 400


def test_malformed_event():
    for event in (None, [], {'queryStringParameters': 'bad'}, {'queryStringParameters': {'scenario': []}}):
        assert lambda_handler(event, None)['statusCode'] == 400


def test_null_query():
    assert lambda_handler({'queryStringParameters': None}, None)['statusCode'] == 200
