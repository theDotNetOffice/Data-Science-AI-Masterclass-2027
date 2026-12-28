"""An extra for lecture 8.5: a small team in CrewAI. It gets its tools from our MCP server, so it needs no other file of ours.

CrewAI needs Python 3.12 or 3.13 and its own environment, because it wants other versions of some packages:
  python -m venv crew-env, then activate it, then:  python -m pip install -r requirements-crew.txt
Start parcel_service.py and tool_server.py first, each in its own terminal, with your normal .venv.
"""
import logging
import os

# CrewAI sends anonymous usage data to its makers. We switch that off, before we load it.
os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
os.environ["CREWAI_TRACING_ENABLED"] = "false"

logging.disable(logging.WARNING)

from crewai import LLM, Agent, Crew, Process, Task
from crewai.mcp import MCPServerHTTP
from crewai.mcp.filters import create_static_tool_filter

llm = LLM(model="ollama/" + os.getenv("OLLAMA_MODEL", "qwen3.5:4b"),
          base_url=os.getenv("OLLAMA_URL", "http://localhost:11434"), temperature=0,
          context_window_size=8192)
reading = create_static_tool_filter(allowed_tool_names=["find_order", "track_parcel", "search_policies"])
shop = MCPServerHTTP(url="http://127.0.0.1:8001/mcp", tool_filter=reading)

researcher = Agent(
    role="Research agent of a small online gift shop",
    goal="Collect the facts about the order, the parcel and our rules",
    backstory="You never guess. You use one tool at a time, and only the tools that you need.",
    mcps=[shop], llm=llm, max_iter=6)
writer = Agent(
    role="Resolution agent of the same shop",
    goal="Answer the customer in two or three short, warm sentences in simple English",
    backstory="You only use the facts of your colleague.",
    llm=llm)

research = Task(description="Find all facts for this message: {message}", expected_output="A short list of facts", agent=researcher)
answer = Task(description="Answer this message: {message}", expected_output="Two or three sentences", agent=writer, context=[research])

team = Crew(agents=[researcher, writer], tasks=[research, answer], process=Process.sequential)

if __name__ == "__main__":
    print(team.kickoff(inputs={"message": "Customer Leo writes: Hello, where is order #10483?"}))
