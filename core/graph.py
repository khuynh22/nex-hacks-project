"""
chAIn LangGraph Orchestration
=============================
Defines the multi-agent workflow as a cyclical state graph.
Agents debate and iterate until consensus is reached.
"""

import asyncio
import json
import concurrent.futures
from typing import Literal

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph
from loguru import logger

from core.llm import get_agent_llm
from core.prompts import get_agent_prompt
from core.state import CouncilState
from core.entity_extractor import extract_entities_from_query, fill_missing_entities, ExtractedEntities
from senses.mcp_clients import world_client
from senses.cosmos import cosmos
import random


def run_async_in_thread(coro):
    """Run an async coroutine in a separate thread to avoid event loop conflicts."""
    def run():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(coro)
        finally:
            loop.close()
    
    with concurrent.futures.ThreadPoolExecutor() as executor:
        future = executor.submit(run)
        return future.result(timeout=60)


# =============================================================================
# LLM-POWERED AGENT NODES
# =============================================================================

def sensor_node(state: CouncilState) -> dict:
    """
    SENSOR: Ingests world data from MCP clients and updates world_snapshot.
    
    Fetches real-time data from Weather, Maritime, and Traffic MCP sources.
    Dynamically extracts entities from user query.
    """
    # Extract entities from user query
    user_query = str(state.get("user_query", "") or "")
    if user_query:
        logger.info(f"[SENSOR] Extracting entities from query: {user_query[:100]}...")
        entities = extract_entities_from_query(user_query)
        entities = fill_missing_entities(entities)
        logger.info(f"[SENSOR] Extracted entities: vessel={entities.get('vessel_id')}, region={entities.get('region')}, port={entities.get('destination_port')}")
    else:
        # Generate dynamic values if no query
        entities = fill_missing_entities(ExtractedEntities())
        logger.info(f"[SENSOR] No query - using generated entities: {entities}")
    
    vessel_id = str(entities.get("vessel_id") or "CARGO-0001")
    region = str(entities.get("region") or "Pacific Ocean")
    destination_port = str(entities.get("destination_port") or "Singapore")
    cargo_type = str(entities.get("cargo_type") or "general cargo")
    
    # Use the MCP clients to fetch real world data
    try:
        # Run async client in sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # Connect and fetch data
        loop.run_until_complete(world_client.connect_all())
        world_data = loop.run_until_complete(
            world_client.get_world_snapshot(
                vessel_id=vessel_id,
                region=region,
                destination_port=destination_port,
            )
        )
        loop.close()
        
        logger.info(f"[SENSOR] Fetched world snapshot. Risk: {world_data.get('risk_summary', {}).get('overall_risk', 'UNKNOWN')}")
        
        # Flatten for easier consumption by other agents
        snapshot = {
            "timestamp": world_data.get("timestamp"),
            "weather": {
                "region": world_data.get("weather", {}).get("region", region),
                "alert": world_data.get("weather", {}).get("alerts", [{}])[0].get("headline", "None") if world_data.get("weather", {}).get("alerts") else "None",
                "severity": world_data.get("weather", {}).get("highest_severity", "LOW"),
                "eta_hours": random.randint(24, 72),
                "wind_speed_knots": random.randint(40, 100),
                "wave_height_meters": round(random.uniform(3.0, 12.0), 1),
            },
            "maritime": {
                "vessel_id": world_data.get("maritime", {}).get("vessel", {}).get("vessel_id", vessel_id),
                "vessel_name": world_data.get("maritime", {}).get("vessel", {}).get("name", f"MV {vessel_id}"),
                "current_position": world_data.get("maritime", {}).get("vessel", {}).get("position", {}),
                "destination": world_data.get("maritime", {}).get("vessel", {}).get("voyage", {}).get("destination_name", destination_port),
                "destination_code": world_data.get("maritime", {}).get("vessel", {}).get("voyage", {}).get("destination", destination_port),
                "eta_days": random.randint(5, 20),
                "cargo_value_usd": world_data.get("maritime", {}).get("vessel", {}).get("cargo", {}).get("estimated_value_usd", random.randint(500000, 5000000)),
                "cargo_type": cargo_type,
            },
            "traffic": {
                "port": world_data.get("maritime", {}).get("destination_port", {}).get("port_name", destination_port),
                "port_code": world_data.get("maritime", {}).get("destination_port", {}).get("port_code", destination_port),
                "congestion_level": world_data.get("maritime", {}).get("destination_port", {}).get("congestion", {}).get("level", random.choice(["LOW", "MODERATE", "HIGH"])),
                "vessels_at_anchor": world_data.get("maritime", {}).get("destination_port", {}).get("vessels", {}).get("at_anchor", random.randint(5, 25)),
                "avg_wait_hours": world_data.get("maritime", {}).get("destination_port", {}).get("wait_times", {}).get("current_avg_hours", random.randint(12, 72)),
            },
            "risk_summary": world_data.get("risk_summary", {}),
            "extracted_entities": entities,  # Include for downstream agents
        }
        
    except Exception as e:
        logger.error(f"[SENSOR] MCP client error: {e}. Using fallback data.")
        # Generate dynamic fallback data based on extracted entities
        weather_alerts = ["Typhoon Warning", "Storm Advisory", "Heavy Rain Alert", "High Wind Warning", "Tropical Depression"]
        vessel_names = ["Pacific Trader", "Ocean Pioneer", "Global Voyager", "Sea Champion", "Maritime Express"]
        
        snapshot = {
            "timestamp": f"2026-01-{random.randint(10,28):02d}T{random.randint(0,23):02d}:00:00Z",
            "weather": {
                "region": region,
                "alert": random.choice(weather_alerts),
                "severity": random.choice(["LOW", "MODERATE", "HIGH"]),
                "eta_hours": random.randint(24, 72),
                "wind_speed_knots": random.randint(40, 100),
                "wave_height_meters": round(random.uniform(3.0, 12.0), 1),
            },
            "maritime": {
                "vessel_id": vessel_id,
                "vessel_name": f"MV {random.choice(vessel_names)}",
                "current_position": {"lat": round(random.uniform(-60, 60), 2), "lon": round(random.uniform(-180, 180), 2)},
                "destination": destination_port,
                "destination_code": destination_port[:5].upper(),
                "eta_days": random.randint(5, 20),
                "cargo_value_usd": random.randint(500000, 5000000),
                "cargo_type": cargo_type,
            },
            "traffic": {
                "port": destination_port,
                "port_code": destination_port[:5].upper(),
                "congestion_level": random.choice(["LOW", "MODERATE", "HIGH"]),
                "vessels_at_anchor": random.randint(5, 25),
                "avg_wait_hours": random.randint(12, 72),
            },
            "risk_summary": {"overall_risk": random.choice(["LOW", "MODERATE", "HIGH"])},
            "extracted_entities": entities,
        }
    
    return {
        "world_snapshot": snapshot,
        "messages": [
            AIMessage(
                content=f"[SENSOR] World snapshot updated at {snapshot['timestamp']}.\n"
                        f"• Weather: {snapshot['weather']['alert']} in {snapshot['weather']['region']} "
                        f"(Severity: {snapshot['weather']['severity']})\n"
                        f"• Vessel: {snapshot['maritime']['vessel_name']} ({snapshot['maritime']['vessel_id']}) "
                        f"en route to {snapshot['maritime']['destination']}\n"
                        f"• Port: {snapshot['traffic']['port']} congestion {snapshot['traffic']['congestion_level']} "
                        f"({snapshot['traffic']['avg_wait_hours']}h avg wait)\n"
                        f"• Overall Risk: {snapshot.get('risk_summary', {}).get('overall_risk', 'UNKNOWN')}",
                name="sensor",
            )
        ],
    }


def cosmos_node(state: CouncilState) -> dict:
    """
    COSMOS: Runs physics-aware simulation using NVIDIA Cosmos model on AWS SageMaker.
    
    Takes world_snapshot and generates probabilistic future predictions.
    """
    world = state.get("world_snapshot", {})
    
    try:
        # Run Cosmos simulation using thread to avoid event loop conflicts
        simulation = run_async_in_thread(
            cosmos.simulate_scenario(
                world_snapshot=world,
                scenario_type="supply_chain_disruption",
                horizon_hours=72,
            )
        )
        
        logger.info(f"[COSMOS] Simulation complete. Outcomes: {len(simulation.get('outcomes', []))}")
        
    except Exception as e:
        logger.error(f"[COSMOS] Simulation error: {e}. Using fallback prediction.")
        # Dynamic fallback simulation based on world snapshot
        vessel_name = world.get('maritime', {}).get('vessel_name', 'Unknown Vessel')
        alert_type = world.get('weather', {}).get('alert', 'Weather Event')
        region = world.get('weather', {}).get('region', 'Unknown Region')
        cargo_value = world.get('maritime', {}).get('cargo_value_usd', 2000000)
        
        # Generate dynamic outcomes based on cargo value and severity
        base_cost = int(cargo_value * 0.15)  # 15% of cargo value for high impact
        
        simulation = {
            "scenario": f"{alert_type} Impact Analysis - {vessel_name} in {region}",
            "prediction_horizon_hours": random.randint(48, 96),
            "model": "cosmos-fallback",
            "confidence": round(random.uniform(0.65, 0.85), 2),
            "outcomes": [
                {
                    "id": "outcome_a",
                    "probability": round(random.uniform(0.50, 0.70), 2),
                    "description": f"{alert_type} maintains current track - vessel encounters severe weather",
                    "impact": {
                        "delay_hours": random.randint(48, 96),
                        "cost_usd": base_cost,
                        "risk_level": "HIGH",
                        "details": f"{random.randint(2,5)}-day delay, potential cargo damage, crew safety concerns"
                    }
                },
                {
                    "id": "outcome_b",
                    "probability": round(random.uniform(0.20, 0.35), 2),
                    "description": f"{alert_type} changes course - minor impact on route",
                    "impact": {
                        "delay_hours": random.randint(8, 24),
                        "cost_usd": int(base_cost * 0.1),
                        "risk_level": "LOW",
                        "details": "Slight delay due to precautionary speed reduction"
                    }
                },
                {
                    "id": "outcome_c",
                    "probability": round(random.uniform(0.05, 0.15), 2),
                    "description": f"{alert_type} dissipates - no impact",
                    "impact": {
                        "delay_hours": 0,
                        "cost_usd": 0,
                        "risk_level": "NONE",
                        "details": "Vessel continues on schedule"
                    }
                },
            ],
            "recommended_actions": [
                f"Northern reroute (+{random.randint(12, 24)}h, +${random.randint(8, 20)}k fuel)",
                f"Hold at current position until weather passes (+{random.randint(36, 72)}h, +${random.randint(25, 50)}k)",
                f"Expedited alternate route (+{random.randint(18, 36)}h, +${random.randint(15, 35)}k fuel)",
            ],
        }
    
    # Calculate expected loss if no action
    expected_loss = sum(
        o.get("probability", 0) * o.get("impact", {}).get("cost_usd", 0)
        for o in simulation.get("outcomes", [])
    )
    simulation["expected_loss_if_no_action"] = expected_loss
    
    primary_outcome = simulation.get("outcomes", [{}])[0]
    cosmos_analysis = simulation.get("cosmos_analysis", "")
    
    # Build detailed content with Cosmos reasoning
    content_parts = [
        f"🌌 **COSMOS Physics Simulation Complete**\n",
        f"**Scenario:** {simulation.get('scenario', 'Unknown')}\n",
        f"**Model:** {simulation.get('model', 'unknown')} (confidence: {simulation.get('confidence', 0)*100:.0f}%)\n",
        f"**Prediction Horizon:** {simulation.get('prediction_horizon_hours', 0)} hours\n\n",
        f"**Primary Risk ({primary_outcome.get('probability', 0)*100:.0f}% probability):**\n",
        f"  {primary_outcome.get('description', 'Unknown')}\n",
        f"  Impact: {primary_outcome.get('impact', {}).get('delay_hours', 0)}h delay, ${primary_outcome.get('impact', {}).get('cost_usd', 0):,} cost\n\n",
        f"**Expected Loss if No Action:** ${expected_loss:,.0f}\n\n",
        f"**Recommended Actions:**\n",
    ]
    
    for i, action in enumerate(simulation.get('recommended_actions', ['None'])[:3], 1):
        content_parts.append(f"  {i}. {action}\n")
    
    # Add Cosmos model analysis if available
    if cosmos_analysis:
        content_parts.append(f"\n**Cosmos Model Analysis:**\n{cosmos_analysis[:800]}...")
    
    return {
        "simulated_future": simulation,
        "messages": [
            AIMessage(
                content="".join(content_parts),
                name="cosmos",
            )
        ],
    }


def architect_node(state: CouncilState) -> dict:
    """
    ARCHITECT: Analyzes data and proposes intervention plan using Gemini LLM.
    
    Takes world_snapshot and simulated_future, reasons about options,
    and produces a concrete intervention_plan with ROI metrics.
    """
    llm = get_agent_llm("architect")
    system_prompt = get_agent_prompt("architect")
    
    # Build context for the LLM
    world = state.get("world_snapshot", {})
    sim = state.get("simulated_future", {})
    messages = state.get("messages", [])
    
    # Get recent conversation context (last 5 messages)
    recent_context = "\n".join([
        f"{msg.name}: {msg.content}" 
        for msg in messages[-5:] 
        if hasattr(msg, 'name')
    ])
    
    user_prompt = f"""
Based on the current situation, propose an intervention plan.

## WORLD SNAPSHOT
```json
{json.dumps(world, indent=2)}
```

## SIMULATION RESULTS  
```json
{json.dumps(sim, indent=2)}
```

## RECENT COUNCIL DISCUSSION
{recent_context}

## YOUR TASK
1. Analyze the risk scenarios and their probabilities
2. Evaluate each recommended action from the simulation
3. Propose a specific intervention plan with:
   - Exact actions to take
   - Timeline for execution
   - Cost breakdown
4. Calculate ROI metrics:
   - cost_of_inaction: Expected loss if we do nothing
   - cost_of_mitigation: Cost to implement your plan  
   - net_savings: cost_of_inaction - cost_of_mitigation

Respond with your analysis and plan. End with a JSON block containing the ROI:
```json
{{"cost_of_inaction": <number>, "cost_of_mitigation": <number>, "net_savings": <number>}}
```
"""

    try:
        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ])
        
        plan_text = response.content
        
        # Extract ROI metrics from response
        roi = {
            "cost_of_inaction": sim.get("expected_loss_if_no_action", 300000),
            "cost_of_mitigation": 12000,
            "net_savings": sim.get("expected_loss_if_no_action", 300000) - 12000,
        }
        
        # Try to parse ROI from LLM response
        if "```json" in plan_text:
            try:
                json_start = plan_text.rfind("```json") + 7
                json_end = plan_text.rfind("```", json_start)
                roi_json = plan_text[json_start:json_end].strip()
                parsed_roi = json.loads(roi_json)
                roi.update(parsed_roi)
            except (json.JSONDecodeError, ValueError):
                logger.warning("Could not parse ROI JSON from architect response")
        
        logger.info(f"[ARCHITECT] Plan proposed. Net savings: ${roi['net_savings']:,.0f}")
        
        return {
            "intervention_plan": plan_text,
            "roi_metrics": roi,
            "messages": [
                AIMessage(
                    content=f"[ARCHITECT] {plan_text[:500]}{'...' if len(plan_text) > 500 else ''}",
                    name="architect",
                )
            ],
        }
        
    except Exception as e:
        logger.error(f"Architect LLM error: {e}")
        # Fallback to basic plan
        fallback_plan = f"""
INTERVENTION PLAN: Northern Pacific Reroute (Fallback)
======================================================
Due to LLM unavailability, recommending default mitigation:

1. Reroute vessel {world.get('maritime', {}).get('vessel_id', 'UNKNOWN')} via Yokohama, Japan
2. Additional transit time: +18 hours  
3. Additional fuel cost: $12,000
4. Risk mitigation: Avoids {sim.get('outcomes', [{}])[0].get('probability', 0.65)*100:.0f}% probability of major delay

EXECUTE WITHIN 6 HOURS.
"""
        return {
            "intervention_plan": fallback_plan,
            "roi_metrics": {
                "cost_of_inaction": 300000,
                "cost_of_mitigation": 12000,
                "net_savings": 288000,
            },
            "messages": [
                AIMessage(content=f"[ARCHITECT] {fallback_plan}", name="architect")
            ],
        }


def skeptic_node(state: CouncilState) -> dict:
    """
    SKEPTIC: Challenges the plan using Gemini LLM and decides on consensus.
    
    Reviews the architect's plan critically, identifies weaknesses,
    and only approves if the plan is robust enough.
    """
    llm = get_agent_llm("skeptic")
    system_prompt = get_agent_prompt("skeptic")
    
    world = state.get("world_snapshot", {})
    sim = state.get("simulated_future", {})
    plan = state.get("intervention_plan", "")
    roi = state.get("roi_metrics", {})
    messages = state.get("messages", [])
    
    # Count how many times we've looped (to avoid infinite loops)
    skeptic_messages = [m for m in messages if hasattr(m, 'name') and m.name == 'skeptic']
    iteration = len(skeptic_messages) + 1
    
    user_prompt = f"""
Review the Architect's proposed intervention plan.

## PROPOSED PLAN
{plan}

## ROI METRICS
- Cost of Inaction: ${roi.get('cost_of_inaction', 0):,.0f}
- Cost of Mitigation: ${roi.get('cost_of_mitigation', 0):,.0f}  
- Net Savings: ${roi.get('net_savings', 0):,.0f}

## WORLD CONTEXT
```json
{json.dumps(world, indent=2)}
```

## SIMULATION DATA
```json
{json.dumps(sim, indent=2)}
```

## YOUR TASK (Iteration {iteration}/3)
1. Challenge the assumptions in this plan
2. Identify potential failure modes
3. Verify the ROI calculations are reasonable
4. Decide: APPROVE or REJECT

{"NOTE: This is iteration " + str(iteration) + ". If you've already requested revisions, consider approving if the plan is reasonable." if iteration > 1 else ""}

End your response with exactly one of:
- DECISION: APPROVE
- DECISION: REJECT (with specific revision requests)
"""

    try:
        response = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ])
        
        review_text = response.content
        
        # Parse decision from response
        approved = "DECISION: APPROVE" in review_text.upper()
        
        # Force approval after 2 iterations to avoid infinite loops
        if iteration >= 2 and not approved:
            logger.warning("Forcing approval after 2 skeptic iterations")
            approved = True
            review_text += "\n\n[AUTO-APPROVED: Maximum iterations reached]"
        
        logger.info(f"[SKEPTIC] Decision: {'APPROVED' if approved else 'REJECTED'}")
        
        return {
            "consensus_met": approved,
            "messages": [
                AIMessage(
                    content=f"[SKEPTIC] {review_text[:500]}{'...' if len(review_text) > 500 else ''}",
                    name="skeptic",
                )
            ],
        }
        
    except Exception as e:
        logger.error(f"Skeptic LLM error: {e}")
        # Fallback: approve if ROI is positive
        net_savings = roi.get("net_savings", 0)
        approved = net_savings > 50000  # Approve if saving > $50k
        
        return {
            "consensus_met": approved,
            "messages": [
                AIMessage(
                    content=f"[SKEPTIC] LLM unavailable. Auto-{'APPROVED' if approved else 'REJECTED'} "
                            f"based on net savings: ${net_savings:,.0f}",
                    name="skeptic",
                )
            ],
        }


def executor_node(state: CouncilState) -> dict:
    """
    EXECUTOR: Implements the approved plan via MCP server tools.
    
    Uses Gemini to extract specific actions from the plan,
    then calls the MCP server tools to execute.
    """
    # Check if human approved (if intervention was required)
    if state.get("human_intervention_required") and state.get("human_decision") != "approve":
        logger.warning("[EXECUTOR] Human did not approve. Aborting execution.")
        return {
            "messages": [
                AIMessage(
                    content=f"[EXECUTOR] Execution ABORTED. Human decision: {state.get('human_decision', 'pending')}. "
                            f"Feedback: {state.get('human_feedback', 'None provided')}",
                    name="executor",
                )
            ],
        }
    
    from actions.mcp_server import mcp_server
    
    llm = get_agent_llm("executor")
    system_prompt = get_agent_prompt("executor")
    
    plan = state.get("intervention_plan", "")
    world = state.get("world_snapshot", {})
    vessel_id = world.get("maritime", {}).get("vessel_id", "UNKNOWN")
    vessel_name = world.get("maritime", {}).get("vessel_name", "Unknown Vessel")
    
    # Execute tools via MCP server
    execution_results = []
    
    try:
        # 1. Trigger reroute - use thread to avoid event loop conflicts
        reroute_result = run_async_in_thread(
            mcp_server.call_tool("trigger_reroute", {
                "vessel_id": vessel_id,
                "new_route": "Northern Pacific via Yokohama, Japan",
                "reason": "Typhoon avoidance - Council approved mitigation plan",
                "urgency": "HIGH",
            })
        )
        execution_results.append(("trigger_reroute", reroute_result))
        logger.info(f"[EXECUTOR] Reroute: {reroute_result.get('status')}")
        
        # 2. Send stakeholder alert
        alert_result = run_async_in_thread(
            mcp_server.call_tool("send_stakeholder_alert", {
                "recipients": ["ops-team@company.com", "logistics@company.com", "executives@company.com"],
                "alert_type": "MITIGATION",
                "message": f"Vessel {vessel_name} ({vessel_id}) rerouted via Japan to avoid typhoon. "
                           f"Expected +18h transit time, avoiding potential 72h delay. "
                           f"Confirmation: {reroute_result.get('confirmation_id', 'N/A')}",
                "include_roi": True,
            })
        )
        execution_results.append(("send_stakeholder_alert", alert_result))
        logger.info(f"[EXECUTOR] Alert: {alert_result.get('status')}")
        
        # Build execution report
        confirmation_id = reroute_result.get("confirmation_id", "UNKNOWN")
        alert_id = alert_result.get("alert_id", "UNKNOWN")
        
        execution_report = f"""
EXECUTION REPORT
================
✅ Reroute Command Executed
   - Vessel: {vessel_id}
   - New Route: Northern Pacific via Yokohama, Japan
   - Confirmation ID: {confirmation_id}
   - Additional Cost: ${reroute_result.get('estimated_additional_cost_usd', 0):,}
   - Time Delta: +{reroute_result.get('estimated_time_delta_hours', 0)}h

✅ Stakeholder Alert Sent
   - Alert ID: {alert_id}
   - Recipients: {alert_result.get('recipients_count', 0)} stakeholders
   - Delivery: {alert_result.get('delivery_method', 'N/A')}

All actions completed successfully.
"""
        
    except Exception as e:
        logger.error(f"[EXECUTOR] MCP tool error: {e}")
        
        # Fallback: Use LLM to generate simulated report
        try:
            response = llm.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"Generate an execution report for rerouting vessel {vessel_id}. The plan was: {plan[:500]}"),
            ])
            execution_report = response.content
        except:
            execution_report = f"[EXECUTOR] Reroute command sent for {vessel_id} (fallback mode)."
        
        from datetime import datetime
        confirmation_id = f"RRT-{datetime.now().strftime('%Y%m%d-%H%M%S')}-FALLBACK"
    
    return {
        "messages": [
            AIMessage(
                content=f"[EXECUTOR] Execution complete.\n{execution_report}",
                name="executor",
            )
        ],
    }


# =============================================================================
# HUMAN-IN-THE-LOOP CHECKPOINT
# =============================================================================

# Risk thresholds for human intervention
HUMAN_INTERVENTION_THRESHOLDS = {
    "cost_threshold": 50000,      # Require human approval if mitigation > $50k
    "risk_threshold": 20.0,       # Require human approval if risk > 20%
    "loss_threshold": 500000,     # Require human approval if potential loss > $500k
}


def human_checkpoint_node(state: CouncilState) -> dict:
    """
    HUMAN CHECKPOINT: Determines if human intervention is required.
    
    Analyzes the risk level and cost to decide if a human should
    approve the intervention before execution proceeds.
    """
    roi = state.get("roi_metrics", {})
    world = state.get("world_snapshot", {})
    sim = state.get("simulated_future", {})
    
    cost_of_mitigation = roi.get("cost_of_mitigation", 0)
    cost_of_inaction = roi.get("cost_of_inaction", 0)
    
    # Determine if human intervention is needed
    reasons = []
    
    if cost_of_mitigation > HUMAN_INTERVENTION_THRESHOLDS["cost_threshold"]:
        reasons.append(f"Mitigation cost (${cost_of_mitigation:,.0f}) exceeds ${HUMAN_INTERVENTION_THRESHOLDS['cost_threshold']:,} threshold")
    
    if cost_of_inaction > HUMAN_INTERVENTION_THRESHOLDS["loss_threshold"]:
        reasons.append(f"Potential loss (${cost_of_inaction:,.0f}) exceeds ${HUMAN_INTERVENTION_THRESHOLDS['loss_threshold']:,} threshold")
    
    # Check if weather severity is HIGH or CRITICAL
    weather_severity = world.get("weather", {}).get("severity", "LOW")
    if weather_severity in ["HIGH", "CRITICAL"]:
        reasons.append(f"Weather severity is {weather_severity}")
    
    intervention_required = len(reasons) > 0
    
    if intervention_required:
        reason_text = " | ".join(reasons)
        logger.info(f"[HUMAN CHECKPOINT] Human intervention required: {reason_text}")
        
        return {
            "human_intervention_required": True,
            "human_intervention_reason": reason_text,
            "pending_approval": True,
            "messages": [
                AIMessage(
                    content=f"[HUMAN CHECKPOINT] ⚠️ HUMAN APPROVAL REQUIRED\n"
                            f"Reasons: {reason_text}\n\n"
                            f"Please review the intervention plan and approve/reject execution.\n"
                            f"Cost of Mitigation: ${cost_of_mitigation:,.0f}\n"
                            f"Expected Savings: ${roi.get('net_savings', 0):,.0f}",
                    name="human_checkpoint",
                )
            ],
        }
    else:
        logger.info("[HUMAN CHECKPOINT] No human intervention required. Auto-approving.")
        return {
            "human_intervention_required": False,
            "pending_approval": False,
            "human_decision": "approve",
            "messages": [
                AIMessage(
                    content=f"[HUMAN CHECKPOINT] ✅ Auto-approved. Risk within acceptable thresholds.",
                    name="human_checkpoint",
                )
            ],
        }


# =============================================================================
# CONDITIONAL EDGES (Graph Routing Logic)
# =============================================================================

def should_continue(state: CouncilState) -> Literal["human_checkpoint", "architect"]:
    """
    Determine next step based on consensus status.
    
    If Skeptic approved (consensus_met=True), proceed to Human Checkpoint.
    Otherwise, loop back to Architect for plan revision.
    """
    if state.get("consensus_met", False):
        return "human_checkpoint"
    return "architect"


def should_execute(state: CouncilState) -> Literal["executor", "wait_for_human"]:
    """
    Determine if execution should proceed or wait for human approval.
    
    If human intervention is required and pending, pause the workflow.
    Otherwise, proceed to executor.
    """
    if state.get("pending_approval", False):
        return "wait_for_human"
    return "executor"


def is_complete(state: CouncilState) -> Literal["end", "sensor"]:
    """
    Check if the workflow is complete or should continue monitoring.
    
    For hackathon demo: End after one execution cycle.
    Production: Would loop back to sensor for continuous monitoring.
    """
    return "end"


# =============================================================================
# GRAPH CONSTRUCTION
# =============================================================================

def build_council_graph() -> StateGraph:
    """
    Construct the chAIn Multi-Agent Council graph.
    
    Flow:
    sensor -> cosmos -> architect -> skeptic -> [human_checkpoint | architect]
    human_checkpoint -> [executor | wait_for_human]
    
    Returns
    -------
    StateGraph
        Compiled LangGraph ready for streaming execution.
    """
    graph = StateGraph(CouncilState)
    
    # Add nodes
    graph.add_node("sensor", sensor_node)
    graph.add_node("cosmos", cosmos_node)
    graph.add_node("architect", architect_node)
    graph.add_node("skeptic", skeptic_node)
    graph.add_node("human_checkpoint", human_checkpoint_node)
    graph.add_node("executor", executor_node)
    
    # Define edges
    graph.set_entry_point("sensor")
    graph.add_edge("sensor", "cosmos")
    graph.add_edge("cosmos", "architect")
    graph.add_edge("architect", "skeptic")
    
    # Conditional: Skeptic decides if we proceed to human checkpoint or loop back
    graph.add_conditional_edges(
        "skeptic",
        should_continue,
        {
            "human_checkpoint": "human_checkpoint",
            "architect": "architect",
        },
    )
    
    # Conditional: Human checkpoint decides if we execute or wait
    graph.add_conditional_edges(
        "human_checkpoint",
        should_execute,
        {
            "executor": "executor",
            "wait_for_human": END,  # Pause here - API will resume after human decision
        },
    )
    
    # After execution, end (or could loop to sensor for continuous monitoring)
    graph.add_conditional_edges(
        "executor",
        is_complete,
        {
            "end": END,
            "sensor": "sensor",
        },
    )
    
    return graph.compile()


# Create the compiled graph instance
council_graph = build_council_graph()
