"""Lecture 8.4: our agent gets its tools from the MCP server, and it decides itself what to search.

Start the delivery company and tool_server.py first, each in its own terminal.
"""
import asyncio

from dotenv import load_dotenv
from mcp import Client

from agent_graph import build_agent, first_message, short

load_dotenv()

TOOL_SERVER = "http://127.0.0.1:8001/mcp"


class ToolClient:
    """It has the same two things as our Toolbox: descriptions, and use. So the agent does not notice any difference."""

    def __init__(self, server=TOOL_SERVER):
        self.server = server  # an address, or a server that lives in the same program
        self.descriptions = [
            short({"name": tool.name, "description": tool.description, "parameters": tool.input_schema})
            for tool in asyncio.run(self.list_tools())]

    async def list_tools(self):
        async with Client(self.server) as client:
            return (await client.list_tools()).tools

    async def call_tool(self, name, facts):
        async with Client(self.server) as client:
            return await client.call_tool("find_order", {"order_id": 10482})  # TODO 1: call the tool that the agent wants: name, facts

    def use(self, name, facts, ticket=None):
        try:
            answer = asyncio.run(self.call_tool(name, facts))
        except Exception as error:
            return f"Error: {error}"
        text = answer.content[0].text
        return f"Error: {' '.join(text.splitlines()[:3])}" if answer.is_error else text

    def only(self, *names):
        """The descriptions of some tools. Not every agent needs all of them."""
        return [one for one in self.descriptions if one["function"]["name"] in names]


def searches_of(messages):
    """What did the agent want to know from our policies?"""
    calls = [call["function"] for message in messages for call in message.get("tool_calls", [])]
    return [call["arguments"].get("question") for call in calls if call["name"] == "search_policies"]


def main():
    try:
        tools = ToolClient()
    except Exception:
        raise SystemExit("The tool server does not answer. Please start tool_server.py in a second terminal.")
    print("Our tool server has", len(tools.descriptions), "tools:")
    for one in tools.descriptions:
        print(f"  {one['function']['name']:16} {one['function']['description'][:80]}")
    print("\nOne call over the wire:", tools.use("find_order", {"order_id": 10482}))

    agent = build_agent(tools.only("find_order", "track_parcel", "search_policies"), tools.use)
    for customer, message in (("Jo", "Thank you, the lamp is lovely!"),
                              ("Nora", "I never used the tea pot from order 10486. Can I still send it back?"),
                              ("Leo", "Hello, where is order #10483?")):
        state = agent.invoke(first_message({"customer": customer, "message": message}))
        print(f"\n{customer}: {message}")
        print("  It searched for:", searches_of(state["messages"]) or "nothing")
        print("  Answer:", state["messages"][-1]["content"])


if __name__ == "__main__":
    main()
