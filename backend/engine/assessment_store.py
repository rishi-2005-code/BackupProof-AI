"""Local-only DynamoDB assessment archive. Never uses real AWS credentials."""
from datetime import datetime, timezone
import json
import os
from uuid import uuid4
import boto3
from botocore.config import Config

ENDPOINT = os.getenv('BACKUPPROOF_DYNAMODB_ENDPOINT', 'http://127.0.0.1:8001')
TABLE = os.getenv('BACKUPPROOF_DYNAMODB_TABLE', 'BackupProofAssessments')
WORKSPACE = 'synthetic-demo'


def client():
    if os.getenv('BACKUPPROOF_DYNAMODB_MODE') == 'aws':
        return boto3.client('dynamodb', region_name=os.getenv('AWS_REGION','us-east-1'),
                            config=Config(connect_timeout=2, read_timeout=4, retries={'total_max_attempts': 1}))
    return boto3.client('dynamodb', endpoint_url=ENDPOINT, region_name='us-east-1',
                        aws_access_key_id='localdemo', aws_secret_access_key='localdemo',
                        config=Config(connect_timeout=2, read_timeout=4,
                                      retries={'total_max_attempts': 1}, proxies={}))


def initialize(db):
    try:
        db.create_table(TableName=TABLE, BillingMode='PAY_PER_REQUEST',
                        AttributeDefinitions=[{'AttributeName': 'workspace', 'AttributeType': 'S'},
                                              {'AttributeName': 'assessment_id', 'AttributeType': 'S'}],
                        KeySchema=[{'AttributeName': 'workspace', 'KeyType': 'HASH'},
                                   {'AttributeName': 'assessment_id', 'KeyType': 'RANGE'}])
    except db.exceptions.ResourceInUseException:
        pass
    db.get_waiter('table_exists').wait(TableName=TABLE, WaiterConfig={'Delay': 1, 'MaxAttempts': 10})


def key(assessment_id):
    return {'workspace': {'S': WORKSPACE}, 'assessment_id': {'S': assessment_id}}


def save(db, assessment):
    now = datetime.now(timezone.utc).isoformat(timespec='microseconds')
    record = {'assessment_id': f'{now}#{uuid4().hex}', 'created_at': now,
              'data_type': 'synthetic', 'assessment': assessment}
    payload = json.dumps(record, ensure_ascii=False, allow_nan=False)
    if len(payload.encode()) > 200_000:
        raise ValueError('Assessment exceeds archive size limit')
    db.put_item(TableName=TABLE, Item={**key(record['assessment_id']), 'payload': {'S': payload}},
                ConditionExpression='attribute_not_exists(assessment_id)')
    return record


def get(db, assessment_id):
    item = db.get_item(TableName=TABLE, Key=key(assessment_id), ConsistentRead=True).get('Item')
    return json.loads(item['payload']['S']) if item else None


def recent(db, limit=20):
    result = db.query(TableName=TABLE, KeyConditionExpression='workspace = :w',
                      ExpressionAttributeValues={':w': {'S': WORKSPACE}},
                      ScanIndexForward=False, Limit=limit, ConsistentRead=True)
    return [json.loads(row['payload']['S']) for row in result.get('Items', [])]


def smoke():
    from backend.engine.patient_impact import patient_impact
    db = client()
    initialize(db)
    record = save(db, patient_impact())
    aid = record['assessment_id']
    try:
        assert get(client(), aid) == record, 'DynamoDB read-back mismatch'
        assert any(row['assessment_id'] == aid for row in recent(client())), 'Record missing from archive'
    finally:
        db.delete_item(TableName=TABLE, Key=key(aid))
    assert get(client(), aid) is None, 'Smoke-test cleanup failed'
    print('PASS: DynamoDB Local table, write, independent read, list and test-record cleanup verified.')


if __name__ == '__main__':
    smoke()
