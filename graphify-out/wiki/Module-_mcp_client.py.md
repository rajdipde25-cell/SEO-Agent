# Module: mcp_client.py

> 13 nodes · cohesion 0.23

## Key Concepts

- **ProviderError** (17 connections) — `backend/app/ai/providers/base.py`
- **MCPClientProvider** (15 connections) — `backend/app/ai/providers/clients/mcp_client.py`
- **._call_mcp_tool()** (6 connections) — `backend/app/ai/providers/clients/mcp_client.py`
- **.chat()** (5 connections) — `backend/app/ai/providers/clients/mcp_client.py`
- **._get_headers()** (3 connections) — `backend/app/ai/providers/clients/mcp_client.py`
- **.health_check()** (3 connections) — `backend/app/ai/providers/clients/mcp_client.py`
- **.list_models()** (3 connections) — `backend/app/ai/providers/clients/mcp_client.py`
- **mcp_client.py** (2 connections) — `backend/app/ai/providers/clients/mcp_client.py`
- **Raised for any provider-side failure (timeout, rate limit, 5xx, bad     response** (1 connections) — `backend/app/ai/providers/base.py`
- **Any** (1 connections)
- **MCP client wrapper exposing model-invoking tools as standard LLMProvider instanc** (1 connections) — `backend/app/ai/providers/clients/mcp_client.py`
- **Wraps an MCP server's completion/chat tool as an LLMProvider.** (1 connections) — `backend/app/ai/providers/clients/mcp_client.py`
- **Call a tool on the MCP server via JSON-RPC or direct HTTP.** (1 connections) — `backend/app/ai/providers/clients/mcp_client.py`

## Relationships

- [LLM Providers Base](LLM_Providers_Base.md) (14 shared connections)
- [Module: .__init__()](Module-_.__init__%28%29.md) (4 shared connections)
- [Module: custom.py](Module-_custom.py.md) (2 shared connections)
- [POEM Entry Builder](POEM_Entry_Builder.md) (1 shared connections)
- [AI Provider Health Check](AI_Provider_Health_Check.md) (1 shared connections)
- [Module: .from_dict()](Module-_.from_dict%28%29.md) (1 shared connections)

## Source Files

- `backend/app/ai/providers/base.py`
- `backend/app/ai/providers/clients/mcp_client.py`

## Audit Trail

- EXTRACTED: 37 (63%)
- INFERRED: 22 (37%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*