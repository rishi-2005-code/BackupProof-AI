"""Lambda proxy adapter for BackupProof's existing synthetic simulation."""
import json
from backend.engine.simulation import SCENARIOS, simulate_winter


def response(code, body):
    return {'statusCode': code, 'headers': {'Content-Type': 'application/json', 'Cache-Control': 'no-store'},
            'body': json.dumps(body, allow_nan=False)}


def lambda_handler(event, context):
    if not isinstance(event, dict):
        return response(400, {'error': 'Expected an API Gateway event'})
    query = event.get('queryStringParameters')
    if query is None:
        query = {}
    if not isinstance(query, dict):
        return response(400, {'error': 'Invalid query parameters'})
    scenario = query.get('scenario', 'cold_fog')
    if not isinstance(scenario, str) or scenario not in SCENARIOS:
        return response(400, {'error': 'Unknown winter scenario', 'allowed': list(SCENARIOS)})
    result = simulate_winter(scenario)
    return response(200, {'execution': 'lambda_handler', 'scenario': scenario,
                          'data_type': 'synthetic', 'summary': result['summary'],
                          'duration_hours': result['duration_hours'], 'limitation': result['limitation']})
