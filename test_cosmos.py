"""Quick test of AWS SageMaker endpoint"""
import boto3
import json
import os
from dotenv import load_dotenv

load_dotenv()

client = boto3.client(
    'sagemaker-runtime',
    region_name='us-east-1',
    aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
    aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
)

endpoint = os.getenv('AWS_COSMOS_ENDPOINT')
print(f"Testing endpoint: {endpoint}")

try:
    response = client.invoke_endpoint(
        EndpointName=endpoint,
        ContentType='application/json',
        Body=json.dumps({"inputs": "Hello, test", "parameters": {"max_new_tokens": 10}})
    )
    result = response['Body'].read().decode()
    print(f"SUCCESS: {result[:200]}")
except Exception as e:
    print(f"ERROR: {type(e).__name__}: {e}")
