# Ask ChatGPT from an MCP client

AskCrawl runs a hosted remote MCP server at `https://api.askcrawl.com/mcp` (Streamable HTTP). There is nothing to install. Add it to Claude, Cursor or any client that supports remote servers:

```json
{
  "mcpServers": {
    "askcrawl": {
      "url": "https://api.askcrawl.com/mcp"
    }
  }
}
```

The client opens a sign-in page where you pick a key or create one with a spending limit, so the assistant can never spend more than that key allows. For a client without OAuth, create a key with the MCP purpose in the [console](https://www.askcrawl.com/console/connect/) and send it as a header:

```json
{
  "mcpServers": {
    "askcrawl": {
      "url": "https://api.askcrawl.com/mcp",
      "headers": { "Authorization": "Bearer ${ASKCRAWL_API_KEY}" }
    }
  }
}
```

Keep the key in your client's secret store or an environment variable, never in a chat.

## Things to ask

```text
Use AskCrawl to quote asking "best crm for small business" 5 times on ChatGPT web in the US.
Run it, then tell me which domains ChatGPT cited and how often HubSpot was mentioned.
What did ChatGPT search for when it answered?
```

Quotes, `find` and `describe` are free; jobs are charged per answer. The tools and their costs are listed in the [MCP docs](https://www.askcrawl.com/docs/mcp/).
