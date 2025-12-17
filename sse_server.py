
import asyncio
import uvicorn
import logging
from contextlib import asynccontextmanager
from typing import Any, Sequence
from fastapi import FastAPI, Request, HTTPException
from sse_starlette.sse import EventSourceResponse
from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.types import Tool, TextContent, ImageContent, EmbeddedResource
import mcp.types as types
import akshare as ak
import uuid

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("trading-mcp")

# Global dictionary to store transports
transports = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Trading MCP Server...")
    yield
    logger.info("Shutting down Trading MCP Server...")
    transports.clear()

app = FastAPI(lifespan=lifespan, title="Trading MCP Server")
server = Server("trading-mcp")

@app.get("/")
async def root():
    return {"status": "ok", "message": "Trading MCP Server is running. Visit /docs for API documentation or use /sse for MCP connection."}

@server.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="get_a_share_market_data",
            description="Get A-share market real-time data (A股市场数据). Returns top N stocks sorted by volume.",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of stocks to return (default: 20)",
                        "default": 20
                    }
                }
            }
        ),
        types.Tool(
            name="get_cailianshe_news",
            description="Get Cailianshe market telegraph/news (财联社电报).",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of news items to return (default: 20)",
                        "default": 20
                    }
                }
            }
        )
    ]

@server.call_tool()
async def call_tool(name: str, arguments: Any) -> Sequence[types.TextContent | types.ImageContent | types.EmbeddedResource]:
    if name == "get_a_share_market_data":
        limit = arguments.get("limit", 20)
        try:
            # Run blocking AkShare call in thread pool
            df = await asyncio.to_thread(ak.stock_zh_a_spot_em)
            
            columns = ['代码', '名称', '最新价', '涨跌幅', '成交量', '成交额', '换手率']
            if not df.empty and all(col in df.columns for col in columns):
                df = df[columns]
            result = df.head(limit).to_json(orient="records", force_ascii=False)
            return [types.TextContent(type="text", text=result)]
        except Exception as e:
            logger.error(f"Error fetching A-share data: {e}")
            return [types.TextContent(type="text", text=f"Error: {str(e)}")]

    elif name == "get_cailianshe_news":
        limit = arguments.get("limit", 20)
        try:
            def fetch_news():
                try:
                    return ak.stock_info_global_cls()
                except AttributeError:
                    return ak.stock_telegraph_cls()
            
            # Run blocking AkShare call in thread pool
            try:
                df = await asyncio.to_thread(fetch_news)
            except AttributeError:
                return [types.TextContent(type="text", text="Error: Interface not found")]
            
            if df.empty:
                return [types.TextContent(type="text", text="No data")]
            result = df.head(limit).to_json(orient="records", force_ascii=False)
            return [types.TextContent(type="text", text=result)]
        except Exception as e:
            logger.error(f"Error fetching Cailianshe news: {e}")
            return [types.TextContent(type="text", text=f"Error: {str(e)}")]
    
    raise ValueError(f"Unknown tool: {name}")

@app.get("/sse")
async def handle_sse(request: Request):
    session_id = str(uuid.uuid4())
    transport = SseServerTransport(f"/messages?session_id={session_id}")
    transports[session_id] = transport
    
    logger.info(f"New SSE connection: {session_id}")
    
    async def event_generator():
        try:
            async with transport.connect_sse(request.scope, request.receive, request._send) as streams:
                read_stream, write_stream = streams
                await server.run(read_stream, write_stream, server.create_initialization_options())
        except asyncio.CancelledError:
            logger.info(f"SSE connection cancelled: {session_id}")
            raise
        except Exception as e:
            logger.error(f"SSE error for {session_id}: {e}")
            raise
        finally:
            if session_id in transports:
                del transports[session_id]
                logger.info(f"Cleaned up session: {session_id}")

    return EventSourceResponse(event_generator())

@app.post("/messages")
async def handle_messages(request: Request):
    session_id = request.query_params.get("session_id")
    if not session_id or session_id not in transports:
        logger.warning(f"Invalid session ID in POST: {session_id}")
        raise HTTPException(status_code=404, detail="Session not found")
    
    transport = transports[session_id]
    await transport.handle_post_message(request.scope, request.receive, request._send)

# Standard API Endpoints for Dify "API Tool" (Fallback/Alternative)
@app.get("/api/a-share-data")
async def api_get_a_share_data(limit: int = 20):
    """
    Get A-share market real-time data.
    """
    try:
        # Run blocking AkShare call in thread pool
        df = await asyncio.to_thread(ak.stock_zh_a_spot_em)
        columns = ['代码', '名称', '最新价', '涨跌幅', '成交量', '成交额', '换手率']
        if not df.empty and all(col in df.columns for col in columns):
            df = df[columns]
        result = df.head(limit).to_dict(orient="records")
        return result
    except Exception as e:
        logger.error(f"API Error (A-share): {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/cailianshe-news")
async def api_get_cailianshe_news(limit: int = 20):
    """
    Get Cailianshe market news.
    """
    try:
        def fetch_news():
            try:
                return ak.stock_info_global_cls()
            except AttributeError:
                return ak.stock_telegraph_cls()
        
        # Run blocking AkShare call in thread pool
        try:
            df = await asyncio.to_thread(fetch_news)
        except AttributeError:
             raise HTTPException(status_code=500, detail="Interface not found")

        if df.empty:
            return []
        result = df.head(limit).to_dict(orient="records")
        return result
    except Exception as e:
        logger.error(f"API Error (News): {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
