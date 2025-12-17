# Trading Data MCP Server (Dify Compatible)

This project provides financial data (A-share market data & Cailianshe news) via **MCP (Model Context Protocol)**, optimized for integration with **Dify**.

It provides two integration methods:
1. **MCP Integration** (Recommended for Dify v1.6.0+ with "HTTP-based MCP" support).
2. **API Tool Integration** (Standard OpenAPI/Swagger for any Dify version).

## Prerequisites

- Python 3.10+
- `pip`

## Installation

```bash
pip install -r requirements.txt
```

## Running the Server

Start the HTTP server (supports both MCP and Standard API):

```bash
python sse_server.py
```

The server will start on `http://0.0.0.0:8000`.

## Integration with Dify

### Method 1: MCP Server (For Dify v1.6.0+)

1. In Dify, go to **Tools** > **MCP** > **Add MCP Server**.
2. Select **HTTP** type.
3. Enter the Server URL:
   ```
   http://host.docker.internal:8000/sse
   ```
   *(Note: If Dify is running in Docker, use `host.docker.internal` or your machine's LAN IP instead of `localhost`)*.
4. Save. You should see the tools `get_a_share_market_data` and `get_cailianshe_news`.

### Method 2: Custom Tool (API / OpenAPI)

If MCP integration fails or you prefer standard API tools:

1. In Dify, go to **Tools** > **Custom**.
2. Click **Create Custom Tool**.
3. Import from URL or Paste Schema.
   - **Schema URL**: `http://host.docker.internal:8000/openapi.json`
   - Or open `http://localhost:8000/openapi.json` in your browser, copy the JSON, and paste it into Dify.
4. This will import `api_get_a_share_data` and `api_get_cailianshe_news` as standard API tools.

## Available Data

1. **A-share Market Data**: Top stocks sorted by activity/volume.
2. **Cailianshe News**: Real-time market telegraphs.
