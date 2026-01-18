"""
Test Real-Time Data Integration
===============================
Tests ALL real-time data sources:
- OpenWeatherMap API (weather)
- USGS API (earthquakes)  
- ExchangeRate-API (currencies)
- Fuel/commodity prices
"""

import asyncio
from senses.mcp_clients import world_client


async def test_weather():
    """Test real weather data."""
    print("=" * 60)
    print("🌤️  TESTING REAL WEATHER DATA (OpenWeatherMap)")
    print("=" * 60)
    
    await world_client.connect_all()
    
    # Test different regions
    regions = ["South China Sea", "Pacific Ocean"]
    
    for region in regions:
        print(f"\n📍 Region: {region}")
        print("-" * 40)
        
        alerts = await world_client.weather.get_alerts(region)
        for alert in alerts:
            print(f"  Source: {alert.get('source')}")
            print(f"  Headline: {alert.get('headline')}")
            print(f"  Severity: {alert.get('severity')}")
            
            if 'raw_data' in alert:
                raw = alert['raw_data']
                print(f"  🌡️ Temperature: {raw.get('temp_celsius')}°C")
                print(f"  💨 Wind: {raw.get('wind_knots')} knots")
                print(f"  💧 Humidity: {raw.get('humidity_pct')}%")
    
    await world_client.disconnect_all()


async def test_earthquakes():
    """Test real earthquake data from USGS."""
    print("\n" + "=" * 60)
    print("🌋 TESTING REAL EARTHQUAKE DATA (USGS)")
    print("=" * 60)
    
    await world_client.connect_all()
    
    eq_data = await world_client.disaster.get_recent_earthquakes(
        min_magnitude=5.0,
        days_back=7,
        region="pacific"
    )
    
    print(f"\nSource: {eq_data.get('source')}")
    summary = eq_data.get('summary', {})
    print(f"Total earthquakes (M5.0+): {summary.get('total_count', 0)}")
    print(f"Critical events: {summary.get('critical_events', 0)}")
    print(f"High impact events: {summary.get('high_impact_events', 0)}")
    print(f"Alert level: {summary.get('alert_level', 'UNKNOWN')}")
    
    print("\nRecent significant earthquakes:")
    for eq in eq_data.get('earthquakes', [])[:5]:
        print(f"  • M{eq['magnitude']} - {eq['location']}")
        print(f"    Impact: {eq['supply_chain_impact']} | Tsunami: {eq['tsunami_warning']}")
    
    await world_client.disconnect_all()


async def test_exchange_rates():
    """Test real exchange rate data."""
    print("\n" + "=" * 60)
    print("💱 TESTING REAL EXCHANGE RATES (ExchangeRate-API)")
    print("=" * 60)
    
    await world_client.connect_all()
    
    rates = await world_client.exchange.get_rates("USD")
    
    print(f"\nSource: {rates.get('source')}")
    print(f"Base: {rates.get('base_currency')}")
    print("\nKey supply chain currencies (vs USD):")
    for currency, rate in rates.get('rates', {}).items():
        print(f"  {currency}: {rate}")
    
    print("\nCurrency risk analysis:")
    for currency, risk in rates.get('supply_chain_impact', {}).items():
        print(f"  {currency}: {risk.get('risk_level')} ({risk.get('change_from_baseline_pct'):+.1f}%)")
    
    await world_client.disconnect_all()


async def test_fuel_prices():
    """Test fuel/commodity prices."""
    print("\n" + "=" * 60)
    print("⛽ TESTING FUEL PRICES (Market Estimates)")
    print("=" * 60)
    
    await world_client.connect_all()
    
    fuel = await world_client.commodity.get_fuel_prices()
    
    print(f"\nSource: {fuel.get('source')}")
    print("\nBunker fuel prices:")
    for fuel_type, data in fuel.get('bunker_prices', {}).items():
        print(f"  {fuel_type}: ${data['price_usd_per_ton']}/ton ({data['change_24h_pct']:+.1f}%)")
    
    print("\nContainer shipping rates:")
    for route, data in fuel.get('container_rates', {}).items():
        print(f"  {route}: ${data['rate_usd_per_feu']}/FEU ({data['trend']})")
    
    impact = fuel.get('impact_analysis', {})
    print(f"\nFuel cost risk: {impact.get('fuel_cost_risk')}")
    
    await world_client.disconnect_all()


async def test_full_snapshot():
    """Test full world snapshot with ALL real data."""
    print("\n" + "=" * 60)
    print("🌍 FULL WORLD SNAPSHOT (ALL DATA SOURCES)")
    print("=" * 60)
    
    await world_client.connect_all()
    
    snapshot = await world_client.get_world_snapshot(
        vessel_id="CARGO-7721",
        region="South China Sea",
        destination_port="USLAX",
    )
    
    print(f"\n⏰ Timestamp: {snapshot['timestamp']}")
    print(f"🚢 Vessel: {snapshot['vessel_id']}")
    
    print("\n📡 Data Sources:")
    for source, provider in snapshot.get('data_sources', {}).items():
        status = "✅ LIVE" if "LIVE" in provider else "🔶 Sim"
        print(f"  {status} {source}: {provider}")
    
    weather = snapshot['weather']
    print(f"\n🌤️ Weather ({weather['region']}):")
    print(f"  Severity: {weather['highest_severity']}")
    if weather['alerts']:
        print(f"  Source: {weather['alerts'][0].get('source')}")
    
    disasters = snapshot.get('natural_disasters', {})
    print(f"\n🌋 Disasters:")
    print(f"  Alert level: {disasters.get('overall_risk', 'UNKNOWN')}")
    eq_data = disasters.get('earthquake_data', {}).get('summary', {})
    print(f"  Recent earthquakes: {eq_data.get('total_count', 0)}")
    
    financial = snapshot.get('financial', {})
    print(f"\n💰 Financial:")
    print(f"  Exchange rates source: {financial.get('exchange_rates', {}).get('source', 'N/A')}")
    print(f"  Fuel prices source: {financial.get('fuel_prices', {}).get('source', 'N/A')}")
    
    risk = snapshot['risk_summary']
    print(f"\n⚠️ Risk Summary:")
    print(f"  Weather: {risk['weather_risk']}")
    print(f"  Port: {risk['port_risk']}")
    print(f"  Route: {risk['route_risk']}")
    print(f"  Disasters: {risk['disaster_risk']}")
    print(f"  Currency: {risk['currency_risk']}")
    print(f"  Fuel: {risk['fuel_risk']}")
    print(f"  ═══════════════════")
    print(f"  OVERALL: {risk['overall_risk']}")
    
    await world_client.disconnect_all()


if __name__ == "__main__":
    print("\n🌍 chAIn Real-Time Data Integration Test")
    print("=" * 60)
    
    asyncio.run(test_weather())
    asyncio.run(test_earthquakes())
    asyncio.run(test_exchange_rates())
    asyncio.run(test_fuel_prices())
    asyncio.run(test_full_snapshot())
    
    print("\n" + "=" * 60)
    print("✅ All tests complete!")
    print("=" * 60)
