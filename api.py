"""
chAIn API Server
================
FastAPI backend that exposes the multi-agent Council as a streaming API.
Connects the frontend chat interface to the LangGraph workflow.
"""

import asyncio
import json
import uuid
from datetime import datetime
from typing import AsyncGenerator, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from pydantic import BaseModel
from loguru import logger

load_dotenv()

app = FastAPI(
    title="chAIn API",
    description="Multi-Agent Supply Chain Intelligence API",
    version="0.1.0",
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Serve frontend static files
@app.get("/")
async def serve_index():
    return FileResponse("frontend/index.html")


# Healthcheck endpoint for Railway
@app.get("/health")
async def healthcheck():
    return {"status": "ok"}

@app.get("/analytics")
async def serve_analytics():
    return FileResponse("frontend/analytics.html")

@app.get("/index.html")
async def serve_index_html():
    return FileResponse("frontend/index.html")

@app.get("/analytics.html")
async def serve_analytics_html():
    return FileResponse("frontend/analytics.html")


# =============================================================================
# REQUEST/RESPONSE MODELS
# =============================================================================

class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    message: str
    max_iterations: int = 3
    risk_threshold: float = 12.0


class AgentUpdate(BaseModel):
    """Model for streaming agent updates."""
    agent: str
    status: str  # "started", "thinking", "completed"
    message: Optional[str] = None
    data: Optional[dict] = None
    timestamp: str


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    timestamp: str
    version: str


class HumanDecisionRequest(BaseModel):
    """Request model for human intervention decision."""
    session_id: str
    decision: str  # "approve", "reject", "modify"
    feedback: Optional[str] = None


# Session storage for pending human interventions
# In production, use Redis or a database
pending_sessions: dict = {}


# =============================================================================
# AGENT MAPPING
# =============================================================================

# Map backend nodes to frontend agent names
NODE_TO_AGENT = {
    "sensor": "observer",
    "cosmos": "cosmos",    # Cosmos gets its own display for physics simulation
    "architect": "architect",
    "skeptic": "skeptical",
    "human_checkpoint": "human",  # Human intervention checkpoint
    "executor": "strategist",
}

AGENT_DESCRIPTIONS = {
    "observer": "Scanning global data sources from MCP sensors...",
    "cosmos": "Running physics-aware simulation on AWS SageMaker...",
    "architect": "Analyzing risks and designing intervention strategies...",
    "skeptical": "Challenging assumptions and validating ROI projections...",
    "human": "Awaiting human approval for high-risk intervention...",
    "strategist": "Finalizing recommendations and execution plan...",
}


# =============================================================================
# API ENDPOINTS
# =============================================================================

# Lazy-load heavy Council components (not at module import time)
def _load_council():
    from core.state import initialize_state, CouncilState
    from core.graph import council_graph
    from langchain_core.messages import HumanMessage
    return initialize_state, CouncilState, council_graph, HumanMessage


@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    Stream multi-agent Council responses for a user query.

    This endpoint:
    1. Initializes a fresh Council state
    2. Injects the user's message
    3. Streams agent updates as Server-Sent Events (SSE)
    4. Returns final summary with ROI analysis
    """
    # Load council components on first request
    initialize_state, CouncilState, council_graph, HumanMessage = _load_council()

    async def generate_events() -> AsyncGenerator[str, None]:
        """Generate SSE events from the Council workflow."""

        # Initialize state
        state = initialize_state()
        state["messages"] = [
            HumanMessage(content=f"[USER QUERY] {request.message}")
        ]
        state["user_query"] = request.message  # For entity extraction
        state["max_iterations"] = request.max_iterations  # Pass to graph

        iteration = 0
        max_iterations = request.max_iterations
        final_risk = 23.0  # Starting risk

        try:
            # Track which agents have been processed
            completed_agents = set()
            current_agent = None
            last_agent_was_skeptic = False

            # Stream the graph execution
            async for event in council_graph.astream(state, stream_mode="updates"):
                for node_name, updates in event.items():
                    agent_name = NODE_TO_AGENT.get(node_name, node_name)

                    # Detect loop back: if we're going from skeptical to architect, it's an iteration
                    if last_agent_was_skeptic and agent_name == "architect":
                        iteration += 1
                        # Calculate risk reduction per iteration
                        final_risk = max(8, 23 - iteration * 5)
                        yield f"data: {json.dumps({'type': 'iteration', 'iteration': iteration + 1, 'risk': final_risk, 'loopBack': True})}\n\n"
                        # Reset completed_agents for architect and skeptical so they can run again
                        completed_agents.discard("architect")
                        completed_agents.discard("skeptical")

                    # Track if current agent is skeptical for next iteration detection
                    last_agent_was_skeptic = (agent_name == "skeptical")

                    # Send "started" event when agent begins
                    if agent_name != current_agent:
                        if current_agent and current_agent not in completed_agents:
                            # Complete previous agent
                            completed_agents.add(current_agent)
                            yield f"data: {json.dumps({'type': 'agent_complete', 'agent': current_agent})}\n\n"

                        current_agent = agent_name
                        yield f"data: {json.dumps({'type': 'agent_start', 'agent': agent_name, 'description': AGENT_DESCRIPTIONS.get(agent_name, 'Processing...')})}\n\n"

                    # Extract message content
                    messages = updates.get("messages", [])
                    for msg in messages:
                        content = msg.content if hasattr(msg, 'content') else str(msg)

                        # Send thinking update - include full agent reasoning (no truncation)
                        # Include iteration number for architect/skeptical to support message stacking
                        yield f"data: {json.dumps({'type': 'agent_thinking', 'agent': agent_name, 'content': content, 'iteration': iteration + 1})}\n\n"

                    # Check for human intervention required
                    if "pending_approval" in updates and updates["pending_approval"]:
                        session_id = str(uuid.uuid4())
                        reason = updates.get("human_intervention_reason", "High risk decision")
                        
                        # Store state for later resumption
                        pending_sessions[session_id] = {
                            "state": state.copy(),
                            "created_at": datetime.now().isoformat(),
                            "reason": reason,
                            "roi": updates.get("roi_metrics", state.get("roi_metrics", {})),
                            "plan": state.get("intervention_plan", ""),
                        }
                        
                        yield f"data: {json.dumps({'type': 'human_intervention_required', 'session_id': session_id, 'reason': reason, 'plan': state.get('intervention_plan', ''), 'roi': state.get('roi_metrics', {})})}\n\n"
                        
                        # Don't continue processing - wait for human decision
                        return

                    # Update final risk when consensus is reached
                    if "consensus_met" in updates:
                        consensus = updates["consensus_met"]
                        if consensus:
                            # Consensus reached - update final risk based on iterations completed
                            final_risk = max(8, 23 - (iteration + 1) * 5)

                    # Extract ROI metrics if available
                    if "roi_metrics" in updates:
                        roi = updates["roi_metrics"]
                        yield f"data: {json.dumps({'type': 'roi_update', 'roi': roi})}\n\n"

                    # Extract intervention plan
                    if "intervention_plan" in updates:
                        plan = updates["intervention_plan"]
                        yield f"data: {json.dumps({'type': 'plan_update', 'plan': plan})}\n\n"

                    # Update state for next iteration
                    for key, value in updates.items():
                        if key == "messages":
                            state["messages"] = state.get("messages", []) + value
                        else:
                            state[key] = value

                    await asyncio.sleep(0.3)  # Small delay for UI smoothness

            # Complete final agent
            if current_agent and current_agent not in completed_agents:
                completed_agents.add(current_agent)
                yield f"data: {json.dumps({'type': 'agent_complete', 'agent': current_agent})}\n\n"

            # Send final summary
            final_summary = generate_final_summary(
                state,
                request.message,
                iteration + 1,
                final_risk
            )

            yield f"data: {json.dumps({'type': 'complete', 'summary': final_summary, 'iterations': iteration + 1, 'finalRisk': final_risk, 'roi': state.get('roi_metrics', {})})}\n\n"

        except Exception as e:
            logger.error(f"Stream error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        generate_events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@app.post("/api/chat")
async def chat(request: ChatRequest):
    """
    Non-streaming chat endpoint for simple requests.
    Returns the complete response after all agents finish.
    """
    # Load council components
    initialize_state, CouncilState, council_graph, HumanMessage = _load_council()

    # Initialize state
    state = initialize_state()
    state["messages"] = [
        HumanMessage(content=f"[USER QUERY] {request.message}")
    ]
    state["user_query"] = request.message  # For entity extraction

    try:
        # Run to completion
        final_state = await council_graph.ainvoke(state)

        # Calculate iterations and risk
        skeptic_msgs = [m for m in final_state.get("messages", [])
                       if hasattr(m, 'name') and m.name == 'skeptic']
        iterations = len(skeptic_msgs)
        final_risk = max(8, 23 - iterations * 5)

        summary = generate_final_summary(
            final_state,
            request.message,
            iterations,
            final_risk
        )

        return {
            "success": True,
            "summary": summary,
            "iterations": iterations,
            "finalRisk": final_risk,
            "roi": final_state.get("roi_metrics", {}),
            "consensus": final_state.get("consensus_met", False),
            "plan": final_state.get("intervention_plan", ""),
        }

    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def generate_final_summary(state: dict, message: str, iterations: int, final_risk: float) -> str:
    """Generate a formatted final summary from the Council state."""

    roi = state.get("roi_metrics", {})
    plan = state.get("intervention_plan", "")
    world = state.get("world_snapshot", {})
    sim = state.get("simulated_future", {})

    # Extract key information
    cost_inaction = roi.get("cost_of_inaction", 300000)
    cost_mitigation = roi.get("cost_of_mitigation", 12000)
    
    # Correct ROI calculation:
    # Net Savings = (Baseline Loss - Residual Loss) - Intervention Cost
    # ROI = Net Savings / Cost × 100

    baseline_loss = int(cost_inaction)
    
    # Northern Reroute option
    northern_cost = int(cost_mitigation * 0.8)
    northern_residual_loss = int(cost_inaction * 0.2)
    northern_net_savings = baseline_loss - northern_residual_loss - northern_cost
    northern_roi = int(northern_net_savings / northern_cost * 100) if northern_cost > 0 else 0

    # Southern Route option
    southern_cost = int(cost_mitigation * 1.2)
    southern_residual_loss = int(cost_inaction * 0.15)
    southern_net_savings = baseline_loss - southern_residual_loss - southern_cost
    southern_roi = int(southern_net_savings / southern_cost * 100) if southern_cost > 0 else 0

    # Combined Strategy option
    combined_cost = int(cost_mitigation)
    combined_residual_loss = int(cost_inaction * 0.1)
    combined_net_savings = baseline_loss - combined_residual_loss - combined_cost
    combined_roi = int(combined_net_savings / combined_cost * 100) if combined_cost > 0 else 0

    vessel_name = world.get("maritime", {}).get("vessel_name", "Unknown Vessel")
    weather_alert = world.get("weather", {}).get("alert", "No alerts")

    # Build ROI options for the table
    roi_options = [
        {
            "name": "Do Nothing",
            "cost": 0,
            "potentialLoss": baseline_loss,
            "netSavings": -baseline_loss,
            "roi": -100,
            "isBaseline": True
        },
        {
            "name": "Northern Reroute (Yokohama)",
            "cost": northern_cost,
            "potentialLoss": northern_residual_loss,
            "netSavings": northern_net_savings,
            "roi": northern_roi,
            "isRecommended": False
        },
        {
            "name": "Southern Route (Philippines)",
            "cost": southern_cost,
            "potentialLoss": southern_residual_loss,
            "netSavings": southern_net_savings,
            "roi": southern_roi,
            "isRecommended": False
        },
        {
            "name": "Combined Strategy",
            "cost": combined_cost,
            "potentialLoss": combined_residual_loss,
            "netSavings": combined_net_savings,
            "roi": combined_roi,
            "isRecommended": True
        },
    ]

    summary = {
        "message": message,
        "iterations": iterations,
        "finalRisk": final_risk,
        "consensus": state.get("consensus_met", True),
        "vessel": vessel_name,
        "weatherAlert": weather_alert,
        "plan": plan if plan else "Reroute recommended",
        "roi": roi,
        "roiOptions": roi_options,
        "recommendations": [
            f"Reroute {vessel_name} via Northern Pacific",
            "Activate backup suppliers in Vietnam",
            "Pre-position inventory at Singapore hub",
        ],
    }

    return json.dumps(summary)


# =============================================================================
# MOCK ENDPOINT (for demo without full backend)
# =============================================================================

@app.post("/api/chat/mock")
async def chat_mock(request: ChatRequest):
    """
    Mock endpoint that simulates the multi-agent workflow.
    Use this for frontend development without the full LangGraph backend.
    """

    async def generate_mock_events() -> AsyncGenerator[str, None]:
        agents = ["observer", "architect", "skeptical", "strategist"]

        for i, agent in enumerate(agents):
            # Agent start
            yield f"data: {json.dumps({'type': 'agent_start', 'agent': agent, 'description': AGENT_DESCRIPTIONS[agent]})}\n\n"
            await asyncio.sleep(1.5)

            # Agent thinking
            thinking_messages = {
                "observer": "Detected typhoon warning in South China Sea. Vessel CARGO-7721 at risk.",
                "architect": "Proposing Northern Pacific reroute via Yokohama. Cost: $12,000. Savings: $288,000.",
                "skeptical": "Validating assumptions... ROI calculation confirmed. Risk reduced by 85%.",
                "strategist": "Executing reroute command. Stakeholders notified. Confirmation: RRT-2026-001.",
            }
            yield f"data: {json.dumps({'type': 'agent_thinking', 'agent': agent, 'content': thinking_messages[agent], 'iteration': 1})}\n\n"
            await asyncio.sleep(1.0)

            # Human intervention after skeptical
            if agent == "skeptical":
                session_id = str(uuid.uuid4())
                pending_sessions[session_id] = {
                    "state": {},
                    "created_at": datetime.now().isoformat(),
                    "reason": "Mitigation cost ($12,000) exceeds threshold | Weather severity is HIGH",
                    "roi": {"cost_of_inaction": 300000, "cost_of_mitigation": 12000, "net_savings": 288000},
                    "plan": "Northern Pacific Reroute via Yokohama, Japan",
                }
                yield f"data: {json.dumps({'type': 'human_intervention_required', 'session_id': session_id, 'reason': 'Mitigation cost ($12,000) exceeds threshold | Weather severity is HIGH', 'plan': 'Northern Pacific Reroute via Yokohama, Japan', 'roi': {'cost_of_inaction': 300000, 'cost_of_mitigation': 12000, 'net_savings': 288000}})}\n\n"
                return  # Stop here and wait for human decision

            # Agent complete
            yield f"data: {json.dumps({'type': 'agent_complete', 'agent': agent})}\n\n"
            await asyncio.sleep(0.5)

        # Final summary
        final_risk = 8
        summary = {
            "message": request.message,
            "iterations": request.max_iterations,
            "finalRisk": final_risk,
            "consensus": True,
            "vessel": "MV Pacific Trader",
            "weatherAlert": "Typhoon Warning",
            "plan": "Northern Pacific Reroute via Yokohama, Japan",
            "roi": {
                "cost_of_inaction": 300000,
                "cost_of_mitigation": 12000,
                "net_savings": 288000,
            },
            "roiOptions": [
                {"name": "Do Nothing", "cost": 0, "potentialLoss": 300000, "netSavings": -300000, "roi": -100, "isBaseline": True},
                {"name": "Northern Reroute", "cost": 12000, "potentialLoss": 45000, "netSavings": 243000, "roi": 2025, "isRecommended": False},
                {"name": "Southern Route", "cost": 18000, "potentialLoss": 38000, "netSavings": 244000, "roi": 1356, "isRecommended": False},
                {"name": "Combined Strategy", "cost": 15000, "potentialLoss": 25000, "netSavings": 260000, "roi": 1733, "isRecommended": True},
            ],
            "recommendations": [
                "Reroute MV Pacific Trader via Northern Pacific",
                "Activate backup suppliers in Vietnam",
                "Pre-position inventory at Singapore hub",
            ],
        }

        yield f"data: {json.dumps({'type': 'complete', 'summary': json.dumps(summary), 'iterations': request.max_iterations, 'finalRisk': final_risk, 'roi': summary['roi']})}\n\n"

    return StreamingResponse(
        generate_mock_events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@app.post("/api/human-decision")
async def submit_human_decision(request: HumanDecisionRequest):
    """
    Submit a human decision for a pending intervention.
    
    This endpoint is called after a human reviews the intervention plan
    and decides to approve, reject, or request modifications.
    """
    session_id = request.session_id
    
    if session_id not in pending_sessions:
        raise HTTPException(status_code=404, detail="Session not found or expired")
    
    session = pending_sessions[session_id]
    state = session["state"]
    
    # Update state with human decision
    state["human_decision"] = request.decision
    state["human_feedback"] = request.feedback
    state["pending_approval"] = False
    
    if request.decision == "approve":
        logger.info(f"[HUMAN] Approved intervention for session {session_id}")
        
        # Continue execution from executor node
        try:
            # Import executor node and run it
            from core.graph import executor_node
            
            result = executor_node(state)
            
            # Merge result into state
            for key, value in result.items():
                if key == "messages":
                    state["messages"] = state.get("messages", []) + value
                else:
                    state[key] = value
            
            # Generate final summary
            summary = generate_final_summary(
                state,
                "Human-approved intervention",
                1,
                8.0  # Final risk after mitigation
            )
            
            # Clean up session
            del pending_sessions[session_id]
            
            return {
                "success": True,
                "decision": "approved",
                "summary": summary,
                "executionComplete": True,
            }
            
        except Exception as e:
            logger.error(f"Execution error after human approval: {e}")
            return {
                "success": False,
                "decision": "approved",
                "error": str(e),
                "executionComplete": False,
            }
    
    elif request.decision == "reject":
        logger.info(f"[HUMAN] Rejected intervention for session {session_id}")
        
        # Clean up session
        del pending_sessions[session_id]
        
        return {
            "success": True,
            "decision": "rejected",
            "feedback": request.feedback,
            "executionComplete": False,
            "message": "Intervention rejected. No actions taken.",
        }
    
    else:  # modify
        logger.info(f"[HUMAN] Requested modification for session {session_id}")
        
        # Keep session active for re-planning
        session["human_feedback"] = request.feedback
        
        return {
            "success": True,
            "decision": "modify",
            "feedback": request.feedback,
            "executionComplete": False,
            "message": "Modification requested. Re-planning required.",
        }


@app.get("/api/pending-sessions")
async def get_pending_sessions():
    """
    Get all pending human intervention sessions.
    Useful for dashboard showing interventions awaiting approval.
    """
    sessions = []
    for session_id, session in pending_sessions.items():
        sessions.append({
            "session_id": session_id,
            "created_at": session["created_at"],
            "reason": session["reason"],
            "roi": session["roi"],
            "plan": session["plan"][:200] if session["plan"] else "",
        })
    
    return {"pending_sessions": sessions, "count": len(sessions)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
