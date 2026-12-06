"""CrewAI agent definitions for Campus Event AI.

These agents are used by the LangGraph workflow nodes. When an LLM provider is
configured (OPENAI_API_KEY etc.), CrewAI executes the agents with the LLM.
When no LLM is configured, the system falls back to the deterministic
RAG+rules engine while preserving the same structured outputs.
"""
from __future__ import annotations

from typing import Any
import os

from backend.app.core.config import settings


def _llm_available() -> bool:
    if settings.llm_provider == "mock":
        return False
    if settings.openai_api_key:
        return True
    # allow other providers via env (e.g. OPENAI_API_BASE for ollama)
    return bool(os.getenv("OPENAI_API_KEY"))


def build_crewai_agents():
    """Build CrewAI agents. Imported lazily so the app can start without CrewAI installed in minimal envs."""
    from crewai import Agent

    llm_model = settings.llm_model
    common = dict(verbose=False, allow_delegation=False, llm=llm_model)

    planner = Agent(
        role="Event Planner",
        goal="Create a complete, practical event proposal that follows college guidelines and fits the budget.",
        backstory=(
            "You are an experienced campus event planner. You use retrieved college guidelines, "
            "venue rules, and the approved cost catalogue to produce structured proposals."
        ),
        **common,
    )

    budget_reviewer = Agent(
        role="Budget Reviewer",
        goal="Review event budgets against the approved cost catalogue and budget limit, flag violations, and suggest alternatives.",
        backstory=(
            "You are a meticulous campus finance reviewer. You verify every line item against the "
            "cost catalogue, identify overspending, and recommend cost-effective changes."
        ),
        **common,
    )

    # Note: Policy reviewer is also defined here for CrewAI completeness, but the
    # actual policy review in the workflow is performed by the separate A2A service.
    policy_reviewer = Agent(
        role="Policy Reviewer",
        goal="Check event proposals for compliance with college guidelines and venue restrictions.",
        backstory=(
            "You are a campus policy compliance officer. You check venue capacity, permissions, "
            "timing restrictions, and prohibited activities, citing source evidence."
        ),
        **common,
    )

    return {"planner": planner, "budget_reviewer": budget_reviewer, "policy_reviewer": policy_reviewer}


def build_planning_task(agent, event: dict[str, Any], context: dict[str, Any]):
    from crewai import Task
    return Task(
        description=(
            "Create a structured event proposal for this request.\n"
            f"Event request: {event}\n"
            f"Retrieved context (summaries): {[{'source':c.get('source'),'page':c.get('page'),'excerpt':(c.get('text') or '')[:200]} for c in (context.get('all') or [])[:6]]}\n"
            "Return a clear proposal including title, objectives, venue, schedule, resources, and budget estimate."
        ),
        expected_output="A structured event proposal with venue, resources, budget estimate, schedule, and evidence references.",
        agent=agent,
    )


def run_crewai_planning_summary(event: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    """Attempt to run CrewAI planner for a narrative summary. Returns dict with status."""
    if not _llm_available():
        return {"used": False, "reason": "No LLM API key configured; deterministic RAG+rules engine used."}
    try:
        from crewai import Crew, Process
        agents = build_crewai_agents()
        task = build_planning_task(agents["planner"], event, context)
        crew = Crew(agents=[agents["planner"]], tasks=[task], process=Process.sequential, verbose=False)
        result = crew.kickoff()
        return {"used": True, "summary": str(result)[:4000]}
    except Exception as e:
        return {"used": False, "reason": f"CrewAI execution unavailable: {e}"}
