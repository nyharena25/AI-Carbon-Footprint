"""
src/api/routes/agent.py
Natural language carbon footprint queries — /api/v1/agent
"""

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class AgentQuery(BaseModel):
    query: str
    streaming: bool = False


@router.post("/query", summary="Natural language carbon footprint query")
async def agent_query(req: AgentQuery):
    """
    Ask the carbon footprint ReACT agent a natural language question.

    Examples:
    - "What is the carbon footprint of 50,000 kWh in Germany?"
    - "Calculate emissions for 5 Paris–Tokyo flights in business class"
    - "Compare 1000L diesel combustion vs 100 GPU A100 hours on GCP"
    - "How many trees offset 10 tonnes of CO2?"

    Requires OPENAI_API_KEY in .env.
    """
    # Import lazily so the app starts without the key
    from src.utils.carbon_agent import run_carbon_agent
    return run_carbon_agent(req.query)


@router.get("/examples", summary="Example agent queries")
def agent_examples():
    return {
        "examples": [
            "Calculate the footprint of 50,000 kWh in France + 3 long-haul flights",
            "What emits more: 1000 litres of diesel or 5,000 kWh on the German grid?",
            "Estimate cloud compute emissions for 8760 CPU hours on AWS",
            "How many trees would offset 25 tCO2e per year?",
            "Compare scope 2 emissions: running servers in France vs Poland",
        ]
    }
