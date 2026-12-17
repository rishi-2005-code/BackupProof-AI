import json
from botocore.stub import Stubber, ANY
from botocore.exceptions import EndpointConnectionError
from fastapi.testclient import TestClient
from backend.main import app
from backend.engine import assessment_store as store
from backend.api import assessment_archive as api

http = TestClient(app)


def test_local_endpoint_and_credentials():
    db = store.client()
    assert db.meta.endpoint_url == 'http://127.0.0.1:8001'
    assert db._request_signer._credentials.access_key == 'localdemo'


def test_store_write():
    db = store.client()
    with Stubber(db) as stub:
        stub.add_response('put_item', {}, {'TableName': store.TABLE, 'Item': ANY,
                                           'ConditionExpression': 'attribute_not_exists(assessment_id)'})
        result = store.save(db, {'data_type':'synthetic', 'coverage': 50})
        assert result['assessment']['coverage'] == 50
        assert result['data_type'] == 'synthetic'
        stub.assert_no_pending_responses()


def test_store_read():
    db = store.client()
    record = {'assessment_id':'demo', 'assessment': {'coverage': 50}}
    with Stubber(db) as stub:
        stub.add_response('get_item', {'Item': {**store.key('demo'), 'payload': {'S':json.dumps(record)}}},
                          {'TableName':store.TABLE, 'Key':store.key('demo'), 'ConsistentRead':True})
        assert store.get(db, 'demo') == record


def test_store_missing():
    db = store.client()
    with Stubber(db) as stub:
        stub.add_response('get_item', {}, {'TableName':store.TABLE, 'Key':store.key('missing'), 'ConsistentRead':True})
        assert store.get(db, 'missing') is None


def test_recent_query():
    db = store.client()
    with Stubber(db) as stub:
        stub.add_response('query', {'Items': [{'payload': {'S':'{"assessment_id":"demo"}'}}]},
                          {'TableName':store.TABLE, 'KeyConditionExpression':'workspace = :w',
                           'ExpressionAttributeValues':{':w':{'S':store.WORKSPACE}},
                           'ScanIndexForward':False, 'Limit':20, 'ConsistentRead':True})
        assert store.recent(db) == [{'assessment_id':'demo'}]


def test_archive_create(monkeypatch):
    monkeypatch.setattr(api, 'patient_impact', lambda **kw: {'data_type':'synthetic', **kw})
    monkeypatch.setattr(store, 'client', lambda: None)
    monkeypatch.setattr(store, 'save', lambda db, assessment: {'assessment':assessment})
    response = http.post('/api/assessment-archive', json={'budget_inr':40000})
    assert response.status_code == 201
    assert response.json()['assessment']['budget_inr'] == 40000


def test_archive_invalid_inputs():
    assert http.post('/api/assessment-archive', json={'budget_inr':-1}).status_code == 422
    assert http.post('/api/assessment-archive', json={'patient_name':'example'}).status_code == 422
    assert http.get('/api/assessment-archive?limit=21').status_code == 422


def test_archive_unavailable(monkeypatch):
    def fail():
        raise EndpointConnectionError(endpoint_url=store.ENDPOINT)
    monkeypatch.setattr(store, 'client', fail)
    assert http.get('/api/assessment-archive').status_code == 503
