"""
NVIDIA Cosmos World Foundation Model Integration
================================================
Physics-aware simulation for supply chain prediction.

This module interfaces with the model deployed on AWS SageMaker.
Returns raw model response - no parsing, no fallbacks.
"""

import json
import os
from typing import Any
import boto3
from dotenv import load_dotenv
from loguru import logger

load_dotenv()

AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_COSMOS_ENDPOINT = os.getenv("AWS_COSMOS_ENDPOINT")


class CosmosSimulator:
    """
    Client for Cosmos model on AWS SageMaker.
    Returns raw model response directly - no parsing, no fallbacks.
    """
    
    def __init__(self):
        """Initialize the Cosmos simulator with AWS SageMaker endpoint."""
        self._runtime = None  # Lazy initialization
    
    @property
    def runtime(self):
        """Lazy-initialize the boto3 client only when actually needed."""
        if self._runtime is None:
            if not AWS_COSMOS_ENDPOINT:
                logger.warning("AWS_COSMOS_ENDPOINT not set. Cosmos simulations may fail.")
            try:
                self._runtime = boto3.client(
                    'sagemaker-runtime',
                    region_name='us-east-1',
                    aws_access_key_id=AWS_ACCESS_KEY_ID,
                    aws_secret_access_key=AWS_SECRET_ACCESS_KEY
                )
            except Exception as e:
                logger.error(f"Failed to initialize boto3 client: {e}")
                raise
        return self._runtime
    
    def get_prediction(self, prompt: str, max_tokens: int = 2048) -> Any:
        """Call the SageMaker endpoint with a prompt."""
        endpoint_name = AWS_COSMOS_ENDPOINT
        
        if not endpoint_name:
            raise ValueError("AWS_COSMOS_ENDPOINT environment variable not set")
        
        payload = {
            "inputs": prompt,
            "parameters": {
                "max_new_tokens": max_tokens,
                "temperature": 0.7,
                "top_p": 0.9
            }
        }
        
        try:
            logger.info(f"[COSMOS] Calling SageMaker endpoint: {endpoint_name}")
            response = self.runtime.invoke_endpoint(
                EndpointName=endpoint_name,
                ContentType='application/json',
                Body=json.dumps(payload)
            )
            
            result = json.loads(response['Body'].read().decode())
            logger.info(f"[COSMOS] Got response from SageMaker")
            return result
        except Exception as e:
            logger.error(f"[COSMOS] SageMaker call failed: {type(e).__name__}: {e}")
            raise
    
    async def simulate_scenario(
        self,
        world_snapshot: dict[str, Any],
        scenario_type: str = "supply_chain_disruption",
        horizon_hours: int = 72,
    ) -> dict[str, Any]:
        """
        Run simulation on the current world state.
        Returns raw model response directly for downstream agents to interpret.
        """
        logger.info(f"Running Cosmos simulation: {scenario_type} for {horizon_hours}h")
        
        # Extract context
        vessel_name = world_snapshot.get('maritime', {}).get('vessel_name', 'Unknown Vessel')
        weather_alert = world_snapshot.get('weather', {}).get('alert', 'Weather Event')
        port = world_snapshot.get('traffic', {}).get('port', 'Unknown Port')
        cargo_value = world_snapshot.get('maritime', {}).get('cargo_value_usd', 2000000)
        weather_severity = world_snapshot.get('weather', {}).get('severity', 'MODERATE')
        
        # Compact prompt for faster response
        prompt = f"""Supply chain risk analysis for {vessel_name} heading to {port}.

Weather: {weather_alert} (Severity: {weather_severity})
Cargo: ${cargo_value:,}

Provide in 200 words:
1. Top 3 risk scenarios with % probability
2. Delay estimate (hours) and cost ($) per scenario  
3. Best mitigation action

Be specific with numbers."""
        
        # Call AWS SageMaker endpoint
        result = self.get_prediction(prompt, max_tokens=1024)
        
        # Extract raw text from response
        raw_text = ""
        if isinstance(result, list) and len(result) > 0:
            raw_text = result[0].get('generated_text', str(result))
        elif isinstance(result, dict):
            raw_text = result.get('generated_text', str(result))
        else:
            raw_text = str(result)
        
        logger.info(f"[COSMOS] Raw response length: {len(raw_text)} chars")
        
        # Return raw response - let architect interpret it
        return {
            "scenario": f"[LIVE] {weather_alert} Impact - {vessel_name} to {port}",
            "prediction_horizon_hours": horizon_hours,
            "model": "cosmos-sagemaker",
            "world_snapshot_summary": {
                "vessel": vessel_name,
                "port": port,
                "weather": weather_alert,
                "congestion": world_snapshot.get('traffic', {}).get('congestion_level', 'Unknown'),
                "cargo_value": world_snapshot.get('maritime', {}).get('cargo_value_usd', 0),
            },
            "model_analysis": raw_text,  # Raw model output
            "timestamp": "2026-01-18T10:00:00Z",
        }


# Singleton instance
cosmos = CosmosSimulator()
