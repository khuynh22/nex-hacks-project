"""
chAIn MCP Server
================
Model Context Protocol server exposing supply chain enterprise tools.

This server implements the MCP specification to expose tools that
can be called by LLM agents for supply chain interventions.

Run standalone:
    python -m actions.mcp_server

Or import and use programmatically:
    from actions.mcp_server import mcp_server
    await mcp_server.call_tool("trigger_reroute", {...})
"""

import asyncio
import json
from datetime import datetime
from typing import Any

from loguru import logger
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolResult,
    ListToolsResult,
    TextContent,
    Tool,
)

# =============================================================================
# TOOL IMPLEMENTATIONS
# =============================================================================

async def trigger_reroute(
    vessel_id: str,
    new_route: str,
    reason: str,
    urgency: str = "HIGH",
) -> dict[str, Any]:
    """
    Trigger a vessel reroute in the logistics management system.
    
    Parameters
    ----------
    vessel_id : str
        The vessel identifier to reroute.
    new_route : str
        Description of the new route.
    reason : str
        Justification for the reroute.
    urgency : str
        Priority level - HIGH, MEDIUM, or LOW.
    
    Returns
    -------
    dict
        Confirmation of reroute request.
    """
    logger.info(f"[MCP] trigger_reroute: {vessel_id} -> {new_route}")
    
    # TODO: Integrate with actual logistics API
    confirmation_id = f"RRT-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    
    return {
        "status": "SUCCESS",
        "confirmation_id": confirmation_id,
        "vessel_id": vessel_id,
        "new_route": new_route,
        "reason": reason,
        "urgency": urgency,
        "estimated_additional_cost_usd": 12000,
        "estimated_time_delta_hours": 18,
        "timestamp": datetime.now().isoformat(),
        "message": f"Reroute command dispatched to vessel {vessel_id}. Captain notified via satellite link.",
    }


async def create_purchase_order(
    supplier_id: str,
    items: list[dict[str, Any]],
    delivery_location: str,
    rush_order: bool = False,
) -> dict[str, Any]:
    """
    Create an emergency purchase order for alternative sourcing.
    
    Parameters
    ----------
    supplier_id : str
        Identifier for the backup supplier.
    items : list
        List of items with 'sku', 'quantity', 'unit_price'.
    delivery_location : str
        Destination for the order.
    rush_order : bool
        Whether to expedite delivery.
    
    Returns
    -------
    dict
        Purchase order confirmation.
    """
    logger.info(f"[MCP] create_purchase_order: {len(items)} items from {supplier_id}")
    
    total_value = sum(
        item.get("quantity", 0) * item.get("unit_price", 0) 
        for item in items
    )
    
    po_number = f"PO-{datetime.now().strftime('%Y%m%d')}-{supplier_id[:4].upper()}"
    
    return {
        "status": "SUCCESS",
        "po_number": po_number,
        "supplier_id": supplier_id,
        "items_count": len(items),
        "total_value_usd": total_value,
        "delivery_location": delivery_location,
        "rush_order": rush_order,
        "estimated_delivery": "2026-01-20" if rush_order else "2026-01-25",
        "timestamp": datetime.now().isoformat(),
        "message": "Purchase order submitted to supplier. Awaiting confirmation.",
    }


async def hedge_commodity(
    commodity: str,
    contract_type: str,
    quantity: float,
    max_price: float,
) -> dict[str, Any]:
    """
    Execute a commodity hedge to lock in prices.
    
    Parameters
    ----------
    commodity : str
        Commodity code (e.g., "CRUDE_OIL", "CONTAINER_RATE").
    contract_type : str
        Type of hedge - "FUTURES", "OPTIONS", "FORWARD".
    quantity : float
        Amount to hedge.
    max_price : float
        Maximum acceptable price per unit.
    
    Returns
    -------
    dict
        Hedge execution confirmation.
    """
    logger.info(f"[MCP] hedge_commodity: {commodity} x {quantity}")
    
    # Simulate execution at 95% of max price
    locked_price = max_price * 0.95
    
    return {
        "status": "SUCCESS",
        "hedge_id": f"HDG-{datetime.now().strftime('%Y%m%d%H%M')}",
        "commodity": commodity,
        "contract_type": contract_type,
        "quantity": quantity,
        "locked_price": locked_price,
        "total_value": locked_price * quantity,
        "expiry_date": "2026-04-17",
        "timestamp": datetime.now().isoformat(),
        "message": f"Hedge position opened for {commodity}. Price locked at ${locked_price:.2f}/unit.",
    }


async def send_stakeholder_alert(
    recipients: list[str],
    alert_type: str,
    message: str,
    include_roi: bool = True,
) -> dict[str, Any]:
    """
    Send alert notification to supply chain stakeholders.
    
    Parameters
    ----------
    recipients : list[str]
        List of stakeholder email addresses or IDs.
    alert_type : str
        Category - "DISRUPTION", "MITIGATION", "STATUS_UPDATE".
    message : str
        Alert content.
    include_roi : bool
        Whether to attach ROI analysis.
    
    Returns
    -------
    dict
        Alert delivery confirmation.
    """
    logger.info(f"[MCP] send_stakeholder_alert: {alert_type} to {len(recipients)} recipients")
    
    return {
        "status": "SUCCESS",
        "alert_id": f"ALT-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "recipients_count": len(recipients),
        "recipients": recipients,
        "alert_type": alert_type,
        "delivery_method": "EMAIL + SMS",
        "include_roi": include_roi,
        "timestamp": datetime.now().isoformat(),
        "message": "Alert dispatched to all stakeholders.",
    }


async def get_vessel_status(vessel_id: str) -> dict[str, Any]:
    """
    Get current status and position of a vessel.
    
    Parameters
    ----------
    vessel_id : str
        The vessel identifier to query.
    
    Returns
    -------
    dict
        Vessel status information.
    """
    logger.info(f"[MCP] get_vessel_status: {vessel_id}")
    
    # Simulated vessel data
    return {
        "status": "SUCCESS",
        "vessel_id": vessel_id,
        "vessel_name": "MV Pacific Trader",
        "position": {"lat": 14.5, "lon": 120.9},
        "heading": 45,
        "speed_knots": 18.5,
        "destination": "USLAX",
        "eta": "2026-01-29T08:00:00Z",
        "cargo_status": "SECURE",
        "fuel_remaining_percent": 72,
        "last_update": datetime.now().isoformat(),
    }


# =============================================================================
# TOOL REGISTRY
# =============================================================================

TOOLS: dict[str, dict] = {
    "trigger_reroute": {
        "function": trigger_reroute,
        "schema": {
            "name": "trigger_reroute",
            "description": "Trigger a vessel reroute in the logistics management system. Use when weather or other disruptions require changing a vessel's planned route.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "vessel_id": {
                        "type": "string",
                        "description": "The vessel identifier (e.g., 'CARGO-7721')"
                    },
                    "new_route": {
                        "type": "string",
                        "description": "Description of the new route (e.g., 'Via Yokohama, Japan')"
                    },
                    "reason": {
                        "type": "string",
                        "description": "Justification for the reroute"
                    },
                    "urgency": {
                        "type": "string",
                        "enum": ["HIGH", "MEDIUM", "LOW"],
                        "default": "HIGH",
                        "description": "Priority level of the reroute"
                    }
                },
                "required": ["vessel_id", "new_route", "reason"]
            }
        }
    },
    "create_purchase_order": {
        "function": create_purchase_order,
        "schema": {
            "name": "create_purchase_order",
            "description": "Create an emergency purchase order for alternative sourcing when supply disruptions require backup suppliers.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "supplier_id": {
                        "type": "string",
                        "description": "Identifier for the backup supplier"
                    },
                    "items": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "sku": {"type": "string"},
                                "quantity": {"type": "number"},
                                "unit_price": {"type": "number"}
                            }
                        },
                        "description": "List of items to order"
                    },
                    "delivery_location": {
                        "type": "string",
                        "description": "Destination for the order"
                    },
                    "rush_order": {
                        "type": "boolean",
                        "default": False,
                        "description": "Whether to expedite delivery"
                    }
                },
                "required": ["supplier_id", "items", "delivery_location"]
            }
        }
    },
    "hedge_commodity": {
        "function": hedge_commodity,
        "schema": {
            "name": "hedge_commodity",
            "description": "Execute a commodity hedge to lock in prices when disruption forecasts indicate price volatility.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "commodity": {
                        "type": "string",
                        "description": "Commodity code (e.g., 'CRUDE_OIL', 'CONTAINER_RATE')"
                    },
                    "contract_type": {
                        "type": "string",
                        "enum": ["FUTURES", "OPTIONS", "FORWARD"],
                        "description": "Type of hedge contract"
                    },
                    "quantity": {
                        "type": "number",
                        "description": "Amount to hedge"
                    },
                    "max_price": {
                        "type": "number",
                        "description": "Maximum acceptable price per unit"
                    }
                },
                "required": ["commodity", "contract_type", "quantity", "max_price"]
            }
        }
    },
    "send_stakeholder_alert": {
        "function": send_stakeholder_alert,
        "schema": {
            "name": "send_stakeholder_alert",
            "description": "Send alert notification to supply chain stakeholders about disruptions or mitigation actions.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "recipients": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of stakeholder email addresses or IDs"
                    },
                    "alert_type": {
                        "type": "string",
                        "enum": ["DISRUPTION", "MITIGATION", "STATUS_UPDATE"],
                        "description": "Category of alert"
                    },
                    "message": {
                        "type": "string",
                        "description": "Alert content"
                    },
                    "include_roi": {
                        "type": "boolean",
                        "default": True,
                        "description": "Whether to attach ROI analysis"
                    }
                },
                "required": ["recipients", "alert_type", "message"]
            }
        }
    },
    "get_vessel_status": {
        "function": get_vessel_status,
        "schema": {
            "name": "get_vessel_status",
            "description": "Get current status and position of a vessel in the fleet.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "vessel_id": {
                        "type": "string",
                        "description": "The vessel identifier to query"
                    }
                },
                "required": ["vessel_id"]
            }
        }
    }
}


# =============================================================================
# MCP SERVER
# =============================================================================

class ChAInMCPServer:
    """
    MCP Server wrapper for programmatic access to tools.
    
    Use this class when you need to call tools directly from Python
    without going through the stdio MCP protocol.
    """
    
    def __init__(self):
        self.tools = TOOLS
    
    def list_tools(self) -> list[dict]:
        """List all available tools and their schemas."""
        return [tool["schema"] for tool in self.tools.values()]
    
    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """
        Execute a tool by name.
        
        Parameters
        ----------
        tool_name : str
            Name of the tool to execute.
        arguments : dict
            Arguments to pass to the tool.
        
        Returns
        -------
        dict
            Tool execution result.
        """
        if tool_name not in self.tools:
            return {
                "status": "ERROR",
                "message": f"Unknown tool: {tool_name}",
                "available_tools": list(self.tools.keys()),
            }
        
        tool_func = self.tools[tool_name]["function"]
        
        try:
            result = await tool_func(**arguments)
            return result
        except Exception as e:
            logger.error(f"Tool execution failed: {tool_name} - {e}")
            return {
                "status": "ERROR",
                "tool": tool_name,
                "message": str(e),
            }


# Create singleton instance for imports
mcp_server = ChAInMCPServer()


# =============================================================================
# STDIO MCP SERVER (for external MCP clients)
# =============================================================================

def create_mcp_server() -> Server:
    """
    Create an MCP server instance for stdio communication.
    
    This is used when running the server as a standalone process
    that communicates with MCP clients via stdin/stdout.
    """
    server = Server("chain-supply-tools")
    
    @server.list_tools()
    async def handle_list_tools() -> ListToolsResult:
        """Handle tools/list request."""
        tools = [
            Tool(
                name=tool["schema"]["name"],
                description=tool["schema"]["description"],
                inputSchema=tool["schema"]["inputSchema"],
            )
            for tool in TOOLS.values()
        ]
        return ListToolsResult(tools=tools)
    
    @server.call_tool()
    async def handle_call_tool(name: str, arguments: dict) -> CallToolResult:
        """Handle tools/call request."""
        logger.info(f"[MCP] Tool call: {name}")
        
        if name not in TOOLS:
            return CallToolResult(
                content=[TextContent(type="text", text=f"Unknown tool: {name}")]
            )
        
        try:
            tool_func = TOOLS[name]["function"]
            result = await tool_func(**arguments)
            
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(result, indent=2))]
            )
        except Exception as e:
            logger.error(f"Tool error: {name} - {e}")
            return CallToolResult(
                content=[TextContent(type="text", text=f"Error: {str(e)}")]
            )
    
    return server


async def run_stdio_server():
    """Run the MCP server using stdio transport."""
    logger.info("Starting chAIn MCP Server (stdio mode)")
    
    server = create_mcp_server()
    
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream)


def main():
    """Entry point for running MCP server."""
    import sys
    
    # Configure logging
    logger.remove()
    logger.add(sys.stderr, level="INFO")
    logger.add("logs/mcp_server.log", rotation="1 day", level="DEBUG")
    
    logger.info("chAIn MCP Server starting...")
    logger.info(f"Available tools: {list(TOOLS.keys())}")
    
    asyncio.run(run_stdio_server())


if __name__ == "__main__":
    main()
