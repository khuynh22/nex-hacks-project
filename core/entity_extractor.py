"""
Entity extraction utility for parsing user queries into structured parameters.
"""
import json
import re
from typing import TypedDict, Optional, Dict, Any
from .llm import get_llm
from .prompts import get_agent_prompt


class ExtractedEntities(TypedDict, total=False):
    vessel_id: Optional[str]
    region: Optional[str]
    destination_port: Optional[str]
    cargo_type: Optional[str]
    risk_type: Optional[str]
    urgency: Optional[str]
    time_horizon: Optional[str]


def extract_entities_from_query(user_query: str) -> ExtractedEntities:
    """
    Use LLM to extract structured entities from a natural language user query.
    
    Args:
        user_query: The user's natural language question/scenario
        
    Returns:
        ExtractedEntities dict with parsed values (None for unspecified fields)
    """
    llm = get_llm()
    prompt = get_agent_prompt("entity_extraction")
    
    try:
        # Call LLM to extract entities
        response = llm.invoke(f"{prompt}\n\nUser Query: {user_query}")
        response_text = str(response.content) if hasattr(response, 'content') else str(response)
        
        # Parse JSON from response
        json_match = re.search(r'\{[^{}]*\}', response_text, re.DOTALL)
        if json_match:
            entities = json.loads(json_match.group())
            
            # Normalize null/empty values to None
            for key in entities:
                if entities[key] in [None, "", "null", "unknown", "unspecified"]:
                    entities[key] = None
                    
            return ExtractedEntities(**entities)
        else:
            print(f"[EntityExtractor] Could not parse JSON from response: {response_text[:200]}")
            return get_default_entities()
            
    except json.JSONDecodeError as e:
        print(f"[EntityExtractor] JSON decode error: {e}")
        return get_default_entities()
    except Exception as e:
        print(f"[EntityExtractor] Error extracting entities: {e}")
        return get_default_entities()


def get_default_entities() -> ExtractedEntities:
    """Return default entities when extraction fails."""
    return ExtractedEntities(
        vessel_id=None,
        region=None,
        destination_port=None,
        cargo_type=None,
        risk_type="general",
        urgency="medium",
        time_horizon="24-48 hours"
    )


def generate_dynamic_vessel_id() -> str:
    """Generate a realistic vessel ID if none provided."""
    import random
    prefixes = ["CARGO", "TANK", "BULK", "CONT", "SHIP"]
    return f"{random.choice(prefixes)}-{random.randint(1000, 9999)}"


def generate_dynamic_region() -> str:
    """Generate a realistic region if none provided."""
    import random
    regions = [
        "South China Sea",
        "Strait of Malacca", 
        "Gulf of Aden",
        "Mediterranean Sea",
        "North Atlantic",
        "Indian Ocean",
        "Caribbean Sea",
        "Baltic Sea"
    ]
    return random.choice(regions)


def generate_dynamic_port() -> str:
    """Generate a realistic destination port if none provided."""
    import random
    ports = [
        "Singapore",
        "Rotterdam",
        "Shanghai",
        "Los Angeles",
        "Dubai",
        "Hamburg",
        "Hong Kong",
        "Busan"
    ]
    return random.choice(ports)


def fill_missing_entities(entities: ExtractedEntities) -> ExtractedEntities:
    """Fill in any missing entities with dynamically generated values."""
    filled: Dict[str, Any] = dict(entities)
    
    if not filled.get("vessel_id"):
        filled["vessel_id"] = generate_dynamic_vessel_id()
        
    if not filled.get("region"):
        filled["region"] = generate_dynamic_region()
        
    if not filled.get("destination_port"):
        filled["destination_port"] = generate_dynamic_port()
        
    if not filled.get("cargo_type"):
        filled["cargo_type"] = "general cargo"
        
    if not filled.get("risk_type"):
        filled["risk_type"] = "general"
        
    if not filled.get("urgency"):
        filled["urgency"] = "medium"
        
    return ExtractedEntities(
        vessel_id=filled.get("vessel_id"),
        region=filled.get("region"),
        destination_port=filled.get("destination_port"),
        cargo_type=filled.get("cargo_type"),
        risk_type=filled.get("risk_type"),
        urgency=filled.get("urgency"),
        time_horizon=filled.get("time_horizon")
    )
