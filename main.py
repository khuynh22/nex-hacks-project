"""
chAIn Entry Point
=================
Streams multi-agent Council updates to the UI.

This is the main entry point that:
1. Initializes the Council state
2. Runs the LangGraph workflow
3. Streams agent updates for real-time visualization

Usage:
    python main.py [--scenario SCENARIO] [--stream]
"""

import argparse
import asyncio
from datetime import datetime

from loguru import logger

from core.state import initialize_state
from core.graph import council_graph


def setup_logging():
    """Configure loguru for structured logging."""
    logger.add(
        "logs/chain_{time}.log",
        rotation="1 day",
        retention="7 days",
        level="DEBUG",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}",
    )


async def run_council_session(
    scenario: str = "default",
    stream_mode: bool = True,
) -> dict:
    """
    Execute a full Council session.
    
    Parameters
    ----------
    scenario : str
        Scenario identifier for the simulation.
    stream_mode : bool
        Whether to stream updates (for UI) or run to completion.
    
    Returns
    -------
    dict
        Final Council state after execution.
    """
    logger.info(f"Starting Council session | Scenario: {scenario}")
    
    # Initialize fresh state
    state = initialize_state()
    
    # Add initial trigger message
    from langchain_core.messages import HumanMessage
    state["messages"] = [
        HumanMessage(content=f"[SYSTEM] Council activated for scenario: {scenario}")
    ]
    
    session_start = datetime.now()
    
    if stream_mode:
        # Stream updates for real-time UI
        logger.info("Running in STREAM mode")
        
        # Accumulate state updates during streaming
        final_state = dict(state)
        
        async for event in council_graph.astream(state, stream_mode="updates"):
            # Each event contains the node name and state updates
            for node_name, updates in event.items():
                logger.info(f"[{node_name.upper()}] State updated")
                
                # Merge updates into final_state
                for key, value in updates.items():
                    if key == "messages" and key in final_state:
                        # Append messages rather than replace
                        final_state["messages"] = final_state.get("messages", []) + value
                    else:
                        final_state[key] = value
                
                # Log messages from this step
                if "messages" in updates:
                    for msg in updates["messages"]:
                        print(f"\n{'='*60}")
                        print(f"🤖 {node_name.upper()}")
                        print(f"{'='*60}")
                        print(msg.content)
                        print()
                
                # Check for consensus
                if updates.get("consensus_met"):
                    logger.info("✅ CONSENSUS REACHED")
                
                # Small delay for demo visibility
                await asyncio.sleep(0.5)
    else:
        # Run to completion
        logger.info("Running in BATCH mode")
        final_state = await council_graph.ainvoke(state)
    
    session_duration = (datetime.now() - session_start).total_seconds()
    
    # Log summary
    logger.info(f"Council session complete | Duration: {session_duration:.1f}s")
    logger.info(f"Consensus met: {final_state.get('consensus_met', False)}")
    logger.info(f"Messages exchanged: {len(final_state.get('messages', []))}")
    
    if final_state.get("roi_metrics"):
        roi = final_state["roi_metrics"]
        logger.info(f"Net savings: ${roi.get('net_savings', 0):,.0f}")
    
    return final_state


def print_final_report(state: dict) -> None:
    """Print a formatted final report."""
    print("\n" + "="*70)
    print("📊 chAIn COUNCIL SESSION REPORT")
    print("="*70)
    
    print("\n📍 WORLD SNAPSHOT:")
    world = state.get("world_snapshot", {})
    if world:
        weather = world.get("weather", {})
        print(f"  • Weather Alert: {weather.get('alert', 'None')}")
        print(f"  • Region: {weather.get('region', 'Unknown')}")
    
    print("\n🔮 SIMULATION RESULTS:")
    sim = state.get("simulated_future", {})
    if sim:
        print(f"  • Scenario: {sim.get('scenario', 'Unknown')}")
        outcomes = sim.get("outcomes", [])
        for outcome in outcomes:
            print(f"  • {outcome.get('probability', 0)*100:.0f}%: {outcome.get('description', '')}")
    
    print("\n📋 INTERVENTION PLAN:")
    plan = state.get("intervention_plan")
    if plan:
        print(plan)
    else:
        print("  No intervention required.")
    
    print("\n💰 ROI ANALYSIS:")
    roi = state.get("roi_metrics", {})
    print(f"  • Cost of Inaction:   ${roi.get('cost_of_inaction', 0):>12,.0f}")
    print(f"  • Cost of Mitigation: ${roi.get('cost_of_mitigation', 0):>12,.0f}")
    print(f"  • Net Savings:        ${roi.get('net_savings', 0):>12,.0f}")
    
    print("\n✅ CONSENSUS STATUS:")
    if state.get("consensus_met"):
        print("  APPROVED - Plan executed successfully")
    else:
        print("  PENDING - Council debate ongoing")
    
    print("\n" + "="*70)


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="chAIn - Autonomous Supply Chain Resilience Oracle"
    )
    parser.add_argument(
        "--scenario",
        type=str,
        default="typhoon-pacific",
        help="Scenario identifier (default: typhoon-pacific)",
    )
    parser.add_argument(
        "--stream",
        action="store_true",
        help="Enable streaming mode for real-time updates",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging",
    )
    
    args = parser.parse_args()
    
    # Setup logging
    if args.debug:
        logger.level("DEBUG")
    setup_logging()
    
    print("\n🚢 chAIn v0.1.0")
    print("━" * 40)
    print(f"Scenario: {args.scenario}")
    print(f"Stream Mode: {'Enabled' if args.stream else 'Disabled'}")
    print("━" * 40 + "\n")
    
    # Run the Council
    final_state = asyncio.run(
        run_council_session(
            scenario=args.scenario,
            stream_mode=args.stream,
        )
    )
    
    # Print final report
    print_final_report(final_state)


if __name__ == "__main__":
    main()
