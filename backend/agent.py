"""
agent.py
LangChain agent that orchestrates fetching tweets and generating a digest.
"""

import json
from datetime import datetime
from typing import Any

import yaml
from langchain.agents import AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate
from langchain_core.language_models import BaseChatModel

from .twitter_tool import FetchTimelineTool


# ---------------------------------------------------------------------------
# LLM factory
# ---------------------------------------------------------------------------

def build_llm(config: dict) -> BaseChatModel:
    provider = config.get("llm_provider", "openai").lower()
    model = config.get("llm_model", "gpt-4o-mini")
    api_keys = config.get("llm_api_keys", {})

    if provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=model,
            api_key=api_keys.get("openai"),
            temperature=0.3,
            streaming=False,
        )
    elif provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=model,
            google_api_key=api_keys.get("gemini"),
            temperature=0.3,
        )
    elif provider == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=model,
            anthropic_api_key=api_keys.get("anthropic"),
            temperature=0.3,
        )
    else:
        raise ValueError(f"Unknown llm_provider: {provider}. Use 'openai', 'gemini', or 'anthropic'.")


# ---------------------------------------------------------------------------
# Agent builder
# ---------------------------------------------------------------------------

REACT_TEMPLATE = """You are a Twitter digest assistant. Answer the following task using the tools available.

You have access to the following tools:
{tools}

Use this format EXACTLY:
Thought: what you need to do
Action: the tool name, one of [{tool_names}]
Action Input: the input to the tool as a JSON object with parameters. Example: {{"count": 200}} or {{"count": 100}}
Observation: the result of the tool
... (repeat Thought/Action/Observation as needed)
Thought: I now have the tweets and can generate the digest
Final Answer: [your full digest here]

USER PREFERENCES:
- Topics of interest: {topics_of_interest}
- Topics to ignore: {topics_to_ignore}
- Minimum engagement threshold: {min_engagement} likes+retweets

DIGEST INSTRUCTIONS:
{agent_prompt}

Today's date: {date}

When using fetch_twitter_timeline tool, always include the count parameter in the Action Input, for example: {{"count": 200}}

Begin!

{input}
{agent_scratchpad}"""


def build_agent(config: dict) -> AgentExecutor:
    llm = build_llm(config)
    tools = [FetchTimelineTool(config=config)]
    prefs = config.get("preferences", {})

    prompt = PromptTemplate(
        template=REACT_TEMPLATE,
        input_variables=["input", "agent_scratchpad", "tools", "tool_names"],
        partial_variables={
            "agent_prompt": config.get("agent_prompt", "Summarize the tweets."),
            "topics_of_interest": ", ".join(prefs.get("topics_of_interest", [])),
            "topics_to_ignore": ", ".join(prefs.get("topics_to_ignore", [])),
            "min_engagement": str(prefs.get("min_engagement", 0)),
            "date": datetime.now().strftime("%B %d, %Y"),
        },
    )

    agent = create_react_agent(llm=llm, tools=tools, prompt=prompt)
    return AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
        max_iterations=5,
        handle_parsing_errors=True,
    )


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------

def run_digest(config: dict) -> dict[str, Any]:
    tweets_to_fetch = config.get("tweets_to_fetch", 200)
    agent_executor = build_agent(config)

    result = agent_executor.invoke({
        "input": (
            f"Please fetch my last {tweets_to_fetch} tweets from my Twitter timeline, "
            "filter them based on my preferences, and generate a digest summary."
        )
    })

    return {
        "digest": result.get("output", ""),
        "generated_at": datetime.now().isoformat(),
    }
