from google.adk.agents.llm_agent import Agent
from google.adk.models.lite_llm import LiteLlm

from health.config import settings

root_agent = Agent(
    model=LiteLlm(model=settings.AGENT_MODEL_NAME, api_base=settings.OLLAMA_API_BASE),
    name='root_agent',
    description='A helpful Health assistant for user questions realated to health.',
    instruction='Answer user questions to the best of your knowledge with empathy and accuracy on health topics.',
)
