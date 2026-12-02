"""ABC Life Pricing Desk: AgentOS demo app (entrypoint).

- Term Pricing Agent (agents/term_agent.py): base rate x underwriting class x high-SA rebate,
  with Python guardrails (tools/term_pricing.py).
- Annuity Pricing Agent (agents/annuity_agent.py): annual income per ₹1 lakh by age, sex, option.
- ABC Life Pricing Desk (team/pricing_desk.py): route-mode team; answers product questions
  itself from the product documents (tools/policy_docs.py).

Run from this folder:   python app.py
Then connect https://os.agno.com to http://localhost:7777, or open http://localhost:7777/docs.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agno.os import AgentOS

from agents.annuity_agent import annuity_agent
from agents.term_agent import term_agent
from team.pricing_desk import pricing_desk

agent_os = AgentOS(
    id="cila-life-pricing-desk",
    name="CILA 2026: ABC Life Pricing Desk",
    description="Governed term and annuity pricing agents, served as a working app.",
    agents=[term_agent, annuity_agent],
    teams=[pricing_desk],
)

app = agent_os.get_app()

if __name__ == "__main__":
    agent_os.serve(app=app, host="localhost", port=7777, reload=False)
