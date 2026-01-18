"""
Live Test for NVIDIA Cosmos Integration via AWS SageMaker
=========================================================
Tests the real Cosmos endpoint with actual supply chain scenarios.
"""

import asyncio
from senses.cosmos_sim import cosmos
from loguru import logger

async def test_cosmos_live():
    """Test the Cosmos simulator with a real world snapshot."""
    
    # Sample world snapshot (similar to what sensor_node produces)
    world_snapshot = {
        "timestamp": "2026-01-18T10:00:00Z",
        "weather": {
            "region": "South China Sea",
            "alert": "Typhoon Warning",
            "severity": "HIGH",
            "eta_hours": 36,
            "wind_speed_knots": 85,
            "wave_height_meters": 8.5,
        },
        "maritime": {
            "vessel_id": "CARGO-0042",
            "vessel_name": "MV Pacific Pioneer",
            "current_position": {"lat": 15.2, "lon": 120.5},
            "destination": "Singapore",
            "eta_days": 7,
            "cargo_value_usd": 2500000,
            "cargo_type": "electronics",
        },
        "traffic": {
            "port": "Singapore",
            "congestion_level": "MODERATE",
            "vessels_at_anchor": 15,
            "avg_wait_hours": 24,
        },
        "risk_summary": {"overall_risk": "HIGH"},
    }
    
    logger.info("=" * 60)
    logger.info("Testing NVIDIA Cosmos Integration")
    logger.info("=" * 60)
    logger.info(f"Endpoint: {cosmos.runtime.meta.endpoint_url}")
    logger.info(f"AWS Region: us-east-1")
    logger.info("=" * 60)
    
    # Test 1: Supply chain disruption simulation
    logger.info("\n[TEST 1] Supply Chain Disruption Simulation")
    try:
        result = await cosmos.simulate_scenario(
            world_snapshot=world_snapshot,
            scenario_type="typhoon_disruption",
            horizon_hours=72,
        )
        logger.success(f"✓ Simulation complete!")
        logger.info(f"  - Scenario: {result.get('scenario')}")
        logger.info(f"  - Horizon: {result.get('prediction_horizon_hours')}h")
        logger.info(f"  - Model: {result.get('model_version')}")
        if 'raw_prediction' in result:
            logger.info(f"  - Response: {str(result['raw_prediction'])[:200]}...")
    except Exception as e:
        logger.error(f"✗ Simulation failed: {e}")
    
    # Test 2: Weather impact prediction
    logger.info("\n[TEST 2] Weather Impact Prediction")
    try:
        weather_data = {
            "alerts": [
                {"headline": "Typhoon KOINU", "severity": "Severe"},
            ],
            "wind_speed_knots": 85,
            "wave_height_meters": 8.5,
        }
        routes = ["Pacific-Singapore", "Transpacific-HK", "Indian-Ocean-Mumbai"]
        
        result = await cosmos.predict_weather_impact(weather_data, routes)
        logger.success(f"✓ Weather prediction complete!")
        logger.info(f"  - Routes analyzed: {result.get('routes_analyzed')}")
        if 'raw_prediction' in result:
            logger.info(f"  - Response: {str(result['raw_prediction'])[:200]}...")
    except Exception as e:
        logger.error(f"✗ Weather prediction failed: {e}")
    
    logger.info("\n" + "=" * 60)
    logger.info("Cosmos Integration Test Complete")
    logger.info("=" * 60)


if __name__ == "__main__":
    asyncio.run(test_cosmos_live())
