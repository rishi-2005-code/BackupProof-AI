"""Explicit opt-in SNS alert for a forecast-driven fictional plan. No patient data."""
import argparse
import json
import os
from backend.engine.advanced import Assessment, demo_plan, weather_signals, evaluate

def check(city,threshold):
    body=Assessment(plan=demo_plan(),signals=weather_signals(city))
    result=evaluate(body,detail=True)
    return {"city":city,"forecast_model":"Open-Meteo / CAMS","planning_threshold":threshold,
            "coverage_percent":result["coverage"],"triggered":result["coverage"]<threshold,
            "limitation":"Uncalibrated fictional plan; not an official warning or actual hospital prediction."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--city",choices=["lucknow","delhi","shimla","mumbai"],default="lucknow")
    p.add_argument("--threshold",type=float,default=70)
    p.add_argument("--publish",action="store_true")
    args=p.parse_args()
    if not 0<=args.threshold<=100:p.error("Threshold must be 0-100")
    result=check(args.city,args.threshold)
    print(json.dumps(result))
    if args.publish and result["triggered"]:
        import boto3
        topic=os.environ["BACKUPPROOF_ALERT_TOPIC_ARN"]
        boto3.client("sns").publish(TopicArn=topic,Subject="BackupProof synthetic preparedness exercise",Message=json.dumps(result))
if __name__=="__main__":main()
