from mcp.server.fastmcp import FastMCP
import akshare as ak
import pandas as pd
import json

# Initialize FastMCP server
mcp = FastMCP("Trading Data Service")

@mcp.tool()
def get_a_share_market_data(limit: int = 20) -> str:
    """
    Get A-share market real-time data (A股市场数据).
    Returns the top N stocks sorted by volume/activity by default from EastMoney.
    
    Args:
        limit: Number of stocks to return (default: 20)
    """
    try:
        # Fetch A-share spot data from EastMoney
        df = ak.stock_zh_a_spot_em()
        
        # Select relevant columns to reduce token usage
        # Columns usually include: 序号, 代码, 名称, 最新价, 涨跌幅, 涨跌额, 成交量, 成交额, 振幅, 最高, 最低, 今开, 昨收, 量比, 换手率, 市盈率-动态, 市净率
        columns = ['代码', '名称', '最新价', '涨跌幅', '成交量', '成交额', '换手率']
        if not df.empty and all(col in df.columns for col in columns):
            df = df[columns]
            
        # Return top N records
        return df.head(limit).to_json(orient="records", force_ascii=False)
    except Exception as e:
        return f"Error fetching A-share data: {str(e)}"

@mcp.tool()
def get_cailianshe_news(limit: int = 20) -> str:
    """
    Get Cailianshe market telegraph/news (财联社电报).
    
    Args:
        limit: Number of news items to return (default: 20)
    """
    try:
        # Fetch Cailianshe telegraph data
        # Note: stock_telegraph_cls was renamed to stock_info_global_cls in newer versions
        # We try the new name first, then fallback
        try:
            df = ak.stock_info_global_cls()
        except AttributeError:
            try:
                df = ak.stock_telegraph_cls()
            except AttributeError:
                return "Error: Could not find Cailianshe interface in akshare (tried stock_info_global_cls and stock_telegraph_cls)"
        
        if df.empty:
            return "No news data found."
            
        # Return top N records
        return df.head(limit).to_json(orient="records", force_ascii=False)
    except Exception as e:
        return f"Error fetching Cailianshe news: {str(e)}"

if __name__ == "__main__":
    mcp.run()
