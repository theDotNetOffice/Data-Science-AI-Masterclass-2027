"""Lecture 8.4: all our tools behind one MCP server. Every program that speaks MCP can use them now.

Run it in its own terminal, and leave it running:  python tool_server.py
Then run tool_client.py in a second terminal. Stop the server with Ctrl + C.
"""
from mcp.server import MCPServer

from shop_tools import MONEY_TOOLS, READ_TOOLS, prepare_shop

server = MCPServer("Our gift shop", log_level="WARNING")
for function in READ_TOOLS + MONEY_TOOLS:
    server.add_tool(function)


if __name__ == "__main__":
    prepare_shop()
    print("The tool server is open at http://127.0.0.1:8001/mcp (stop with Ctrl + C)")
    server.run("streamable-http", host="127.0.0.1", port=8001)
