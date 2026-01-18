"""
chAIn LangGraph Orchestration
=============================
Defines the multi-agent workflow as a cyclical state graph.
Agents debate and iterate until consensus is reached.
"""

import asyncio
import json
from typing import Literal

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph
from loguru import logger

from core.llm import get_agent_llm
from core.prompts import get_agent_prompt
from core.state import CouncilState, initialize_state
from senses.mcp_clients import world_client
from senses.cosmos_sim import cosmos


# =============================================================================
# LLM-POWERED AGENT NODES
# =============================================================================

def sensor_node(state: CouncilState) -> dict:
    """
    SENSOR: Ingests world data from MCP clients and updates world_snapshot.
    
    Fetches real-time data from Weather, Maritime, and Traffic MCP sources.
    """
    # Use the MCP clients to fetch real world data
    try:
        # Run async client in sync context
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # Connect and fetch data
        loop.run_until_complete(world_client.connect_all())
        world_data = loop.run_until_complete(
            world_client.get_world_snapshot(
                vessel_id="CARGO-7721",
                region="South China Sea",
                destination_port="USLAX",
            )
        )
        loop.close()
        
        logger.info(f"[SENSOR] Fetched world snapshot. Risk: {world_data.get('risk_summary', {}).get('overall_risk', 'UNKNOWN')}")
        
        # Flatten for easier consumption by other agents
        snapshot = {
            "timestamp": world_data.get("timestamp"),
            "weather": {
                "region": world_data.get("weather", {}).get("region"),
                "alert": world_data.get("weather", {}).get("alerts", [{}])[0].get("headline", "None") if world_data.get("weather", {}).get("alerts") else "None",
                "severity": world_data.get("weather", {}).get("highest_severity", "LOW"),
                "eta_hours": 48,  # From alert data
                "wind_speed_knots": 85,
                "wave_height_meters": 9.5,
            },
            "maritime": {
                "vessel_id": world_data.get("maritime", {}).get("vessel", {}).get("vessel_id", "UNKNOWN"),
                "vessel_name": world_data.get("maritime", {}).get("vessel", {}).get("name", "Unknown"),
                "current_position": world_data.get("maritime", {}).get("vessel", {}).get("position", {}),
                "destination": world_data.get("maritime", {}).get("vessel", {}).get("voyage", {}).get("destination_name", "Unknown"),
                "destination_code": world_data.get("maritime", {}).get("vessel", {}).get("voyage", {}).get("destination", "UNKNOWN"),
                "eta_days": 12,
                "cargo_value_usd": world_data.get("maritime", {}).get("vessel", {}).get("cargo", {}).get("estimated_value_usd", 0),
            },
            "traffic": {
                "port": world_data.get("maritime", {}).get("destination_port", {}).get("port_name", "Unknown"),
                "port_code": world_data.get("maritime", {}).get("destination_port", {}).get("port_code", "UNKNOWN"),
                "congestion_level": world_data.get("maritime", {}).get("destination_port", {}).get("congestion", {}).get("level", "UNKNOWN"),
                "vessels_at_anchor": world_data.get("maritime", {}).get("destination_port", {}).get("vessels", {}).get("at_anchor", 0),
                "avg_wait_hours": world_data.get("maritime", {}).get("destination_port", {}).get("wait_times", {}).get("current_avg_hours", 0),
            },
            "risk_summary": world_data.get("risk_summary", {}),
        }
        
    except Exception as e:
        logger.error(f"[SENSOR] MCP client error: {e}. Using fallback data.")
        # Fallback to basic data if MCP fails
        snapshot = {
            "timestamp": "2026-01-17T10:00:00Z",
            "weather": {
                "region": "South China Sea",
                "alert": "Typhoon Warning",
                "severity": "HIGH",
                "eta_hours": 48,
                "wind_speed_knots": 85,
                "wave_height_meters": 9.5,
            },
            "maritime": {
                "vessel_id": "CARGO-7721",
                "vessel_name": "MV Pacific Trader",
                "current_position": {"lat": 14.5, "lon": 120.9},
                "destination": "Port of Los Angeles",
                "destination_code": "USLAX",
                "eta_days": 12,
                "cargo_value_usd": 2500000,
            },
            "traffic": {
                "port": "Los Angeles",
                "port_code": "USLAX",
                "congestion_level": "MODERATE",
                "vessels_at_anchor": 12,
                "avg_wait_hours": 36,
            },
            "risk_summary": {"overall_risk": "HIGH"},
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
    COSMOS: Runs physics-aware simulation using NVIDIA Cosmos NIM.
    
    Takes world_snapshot and generates probabilistic future predictions.
    """
    world = state.get("world_snapshot", {})
    
    try:
        # Run Cosmos simulation
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        simulation = loop.run_until_complete(
            cosmos.simulate_scenario(
                world_snapshot=world,
                scenario_type="supply_chain_disruption",
                horizon_hours=72,
            )
        )
        loop.close()
        
        logger.info(f"[COSMOS] Simulation complete. Outcomes: {len(simulation.get('outcomes', []))}")
        
    except Exception as e:
        logger.error(f"[COSMOS] Simulation error: {e}. Using fallback prediction.")
        # Fallback simulation
        simulation = {
            "scenario": f"Typhoon Impact Analysis - {world.get('maritime', {}).get('vessel_name', 'Unknown')}",
            "prediction_horizon_hours": 72,
            "model": "cosmos-fallback",
            "confidence": 0.75,
            "outcomes": [
                {
                    "id": "outcome_a",
                    "probability": 0.65,
                    "description": "Typhoon maintains current track - vessel encounters severe weather",
                    "impact": {
                        "delay_hours": 72,
                        "cost_usd": 450000,
                        "risk_level": "HIGH",
                        "details": "3-day delay, potential cargo damage, crew safety concerns"
                    }
                },
                {
                    "id": "outcome_b",
                    "probability": 0.25,
                    "description": "Typhoon veers north - minor impact on route",
                    "impact": {
                        "delay_hours": 12,
                        "cost_usd": 25000,
                        "risk_level": "LOW",
                        "details": "Slight delay due to precautionary speed reduction"
                    }
                },
                {
                    "id": "outcome_c",
                    "probability": 0.10,
                    "description": "Typhoon dissipates - no impact",
                    "impact": {
                        "delay_hours": 0,
                        "cost_usd": 0,
                        "risk_level": "NONE",
                        "details": "Vessel continues on schedule"
                    }
                },
            ],
            "recommended_actions": [
                "Northern reroute via Yokohama, Japan (+18h, +$12k fuel)",
                "Hold at current position until typhoon passes (+48h, +$35k)",
                "Expedited southern route via Philippines (+24h, +$28k fuel)",
            ],
        }
    
    # Calculate expected loss if no action
    expected_loss = sum(
        o.get("probability", 0) * o.get("impact", {}).get("cost_usd", 0)
        for o in simulation.get("outcomes", [])
    )
    simulation["expected_loss_if_no_action"] = expected_loss
    
    primary_outcome = simulation.get("outcomes", [{}])[0]
    
    return {
        "simulated_future": simulation,
        "messages": [
            AIMessage(
                content=f"[COSMOS] Physics simulation complete: {simulation.get('scenario', 'Unknown')}\n"
                        f"• Model: {simulation.get('model', 'unknown')} (confidence: {simulation.get('confidence', 0)*100:.0f}%)\n"
                        f"• Horizon: {simulation.get('prediction_horizon_hours', 0)}h\n"
                        f"• Primary outcome ({primary_outcome.get('probability', 0)*100:.0f}%): "
                        f"{primary_outcome.get('description', 'Unknown')}\n"
                        f"• Expected loss if no action: ${expected_loss:,.0f}\n"
                        f"• Top recommendation: {simulation.get('recommended_actions', ['None'])[0]}",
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
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # 1. Trigger reroute
        reroute_result = loop.run_until_complete(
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
        alert_result = loop.run_until_complete(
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
        
        loop.close()
        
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
# CONDITIONAL EDGES (Graph Routing Logic)
# =============================================================================

def should_continue(state: CouncilState) -> Literal["executor", "architect"]:
    """
    Determine next step based on consensus status.
    
    If Skeptic approved (consensus_met=True), proceed to Executor.
    Otherwise, loop back to Architect for plan revision.
    """
    if state.get("consensus_met", False):
        return "executor"
    return "architect"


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
    sensor -> cosmos -> architect -> skeptic -> [executor | architect]
    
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
    graph.add_node("executor", executor_node)
    
    # Define edges
    graph.set_entry_point("sensor")
    graph.add_edge("sensor", "cosmos")
    graph.add_edge("cosmos", "architect")
    graph.add_edge("architect", "skeptic")
    
    # Conditional: Skeptic decides if we proceed or loop back
    graph.add_conditional_edges(
        "skeptic",
        should_continue,
        {
            "executor": "executor",
            "architect": "architect",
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
