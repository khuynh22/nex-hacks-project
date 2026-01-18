"""
chAIn API Server
================
FastAPI backend that exposes the multi-agent Council as a streaming API.
Connects the frontend chat interface to the LangGraph workflow.
"""

import asyncio
import json
import os
from datetime import datetime
from typing import AsyncGenerator, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from loguru import logger

load_dotenv()

# Import the Council components
from core.state import initialize_state, CouncilState
from core.graph import council_graph
from langchain_core.messages import HumanMessage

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


# =============================================================================
# AGENT MAPPING
# =============================================================================

# Map backend nodes to frontend agent names
NODE_TO_AGENT = {
    "sensor": "observer",
    "cosmos": "observer",  # Both are part of "observation" phase
    "architect": "architect",
    "skeptic": "skeptical",
    "executor": "strategist",
}

AGENT_DESCRIPTIONS = {
    "observer": "Scanning global data sources and running simulations...",
    "architect": "Analyzing risks and designing intervention strategies...",
    "skeptical": "Challenging assumptions and validating ROI projections...",
    "strategist": "Finalizing recommendations and execution plan...",
}


# =============================================================================
# API ENDPOINTS
# =============================================================================

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        version="0.1.0",
    )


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

    async def generate_events() -> AsyncGenerator[str, None]:
        """Generate SSE events from the Council workflow."""

        # Initialize state
        state = initialize_state()
        state["messages"] = [
            HumanMessage(content=f"[USER QUERY] {request.message}")
        ]

        iteration = 0
        max_iterations = request.max_iterations
        final_risk = 23.0  # Starting risk

        try:
            # Track which agents have been processed
            completed_agents = set()
            current_agent = None

            # Stream the graph execution
            async for event in council_graph.astream(state, stream_mode="updates"):
                for node_name, updates in event.items():
                    agent_name = NODE_TO_AGENT.get(node_name, node_name)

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

                        # Send thinking update
                        yield f"data: {json.dumps({'type': 'agent_thinking', 'agent': agent_name, 'content': content[:200]})}\n\n"

                    # Check for consensus/iteration
                    if "consensus_met" in updates:
                        consensus = updates["consensus_met"]
                        if not consensus and iteration < max_iterations - 1:
                            iteration += 1
                            # Simulate risk reduction per iteration
                            final_risk = max(8, 23 - iteration * 5)
                            yield f"data: {json.dumps({'type': 'iteration', 'iteration': iteration + 1, 'risk': final_risk, 'loopBack': True})}\n\n"
                        else:
                            final_risk = max(8, 23 - (iteration + 1) * 5)

                    # Extract ROI metrics if available
                    if "roi_metrics" in updates:
                        roi = updates["roi_metrics"]
                        yield f"data: {json.dumps({'type': 'roi_update', 'roi': roi})}\n\n"

                    # Extract intervention plan
                    if "intervention_plan" in updates:
                        plan = updates["intervention_plan"]
                        yield f"data: {json.dumps({'type': 'plan_update', 'plan': plan[:500]})}\n\n"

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

    # Initialize state
    state = initialize_state()
    state["messages"] = [
        HumanMessage(content=f"[USER QUERY] {request.message}")
    ]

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


def generate_final_summary(state: CouncilState, message: str, iterations: int, final_risk: float) -> str:
    """Generate a formatted final summary from the Council state."""

    roi = state.get("roi_metrics", {})
    plan = state.get("intervention_plan", "")
    world = state.get("world_snapshot", {})
    sim = state.get("simulated_future", {})

    # Extract key information
    cost_inaction = roi.get("cost_of_inaction", 300000)
    cost_mitigation = roi.get("cost_of_mitigation", 12000)
    net_savings = roi.get("net_savings", cost_inaction - cost_mitigation)

    vessel_name = world.get("maritime", {}).get("vessel_name", "Unknown Vessel")
    weather_alert = world.get("weather", {}).get("alert", "No alerts")

    # Build ROI options for the table
    roi_options = [
        {
            "name": "Do Nothing",
            "cost": 0,
            "potentialLoss": int(cost_inaction),
            "netSavings": int(-cost_inaction),
            "roi": -100,
            "isBaseline": True
        },
        {
            "name": "Northern Reroute (Yokohama)",
            "cost": int(cost_mitigation * 0.8),
            "potentialLoss": int(cost_inaction * 0.2),
            "netSavings": int(net_savings * 0.9),
            "roi": int((net_savings * 0.9) / (cost_mitigation * 0.8) * 100) if cost_mitigation > 0 else 0,
            "isRecommended": False
        },
        {
            "name": "Southern Route (Philippines)",
            "cost": int(cost_mitigation * 1.2),
            "potentialLoss": int(cost_inaction * 0.15),
            "netSavings": int(net_savings * 0.85),
            "roi": int((net_savings * 0.85) / (cost_mitigation * 1.2) * 100) if cost_mitigation > 0 else 0,
            "isRecommended": False
        },
        {
            "name": "Combined Strategy",
            "cost": int(cost_mitigation),
            "potentialLoss": int(cost_inaction * 0.1),
            "netSavings": int(net_savings),
            "roi": int(net_savings / cost_mitigation * 100) if cost_mitigation > 0 else 0,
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
        "plan": plan[:1000] if plan else "Reroute recommended",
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
            yield f"data: {json.dumps({'type': 'agent_thinking', 'agent': agent, 'content': thinking_messages[agent]})}\n\n"
            await asyncio.sleep(1.0)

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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
