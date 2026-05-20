import threading
import time
import yfinance as yf
from datetime import datetime, timedelta
import os
from insert_function import insert_most_followed_stock
from database_config import get_curser

server_config = os.getenv("server_config")

# Custom ticker mappings for Yahoo Finance
custom_mappings = {
    'SBSW': 'SBSW',
    'ANGPY': 'ANGPY',
    'IMPUY': 'IMPUY',
    'IVN': 'IVN.TO',
    'NGLOY': 'NGLOY',
    'GLEN': 'GLEN.L',
    'PPLT': 'PPLT',
    'PLG': 'PLG',
    'PTM.TO': 'PTM.TO',
    'ELR.TO': 'ELR.TO',
    'LZM': 'LZM',
    'BRVO': 'BRVO.V',
    'GENM.TO': 'GENM.TO',
    'CLRMF': 'CLRMF',
    'NAM.V': 'NAM.V',
    'CHN.AX': 'CHN.AX',
    'ZIM.AX': 'ZIM.AX',
    'POD.AX': 'POD.AX',
    'SPD.AX': 'SPD.AX',
    'PALL': 'PALL',
    'VO.V': 'VO.V',
}

# Exchange suffix mappings for Yahoo Finance
exchange_mappings = {
    'TSXV': '.V',
    'TSX.V': '.V',
    'TSX': '.TO',
    'NYSE': '',
    'NYSE Arca': '',
    'LSE': '.L',
    'LONDON': '.L',
    'ASX': '.AX',
    'CNE': '.CN',
    'BRUSSELS': '.BR',
    'TOKYO': '.T',
    'HKEX': '.HK',
    'OTC': ''
}

# Column 1: Most Watched PGM
most_watched = [
    {"Name": "Sibanye Stillwater", "Country": "South Africa", "Ticker": "SBSW", "tv_ticker": "SBSW", "Stock exchange": "NYSE", "stock_exchange_tv": "NYSE"},
    {"Name": "Valterra Platinum (Anglo Plat)", "Country": "South Africa", "Ticker": "ANGPY", "tv_ticker": "ANGPY", "Stock exchange": "OTC", "stock_exchange_tv": "OTC"},
    {"Name": "Impala Platinum Holdings", "Country": "South Africa", "Ticker": "IMPUY", "tv_ticker": "IMPUY", "Stock exchange": "OTC", "stock_exchange_tv": "OTC"},
    {"Name": "Ivanhoe Mines (Platreef)", "Country": "Canada", "Ticker": "IVN", "tv_ticker": "IVN", "Stock exchange": "TSX", "stock_exchange_tv": "TSX"},
    {"Name": "Anglo American", "Country": "UK", "Ticker": "NGLOY", "tv_ticker": "NGLOY", "Stock exchange": "OTC", "stock_exchange_tv": "OTC"},
    {"Name": "Glencore (PGM recycling)", "Country": "UK", "Ticker": "GLEN", "tv_ticker": "GLEN", "Stock exchange": "LSE", "stock_exchange_tv": "LSE"},
    {"Name": "Aberdeen Platinum ETF", "Country": "USA", "Ticker": "PPLT", "tv_ticker": "PPLT", "Stock exchange": "NYSE", "stock_exchange_tv": "NYSE"},
]

# Column 2: Platinum Focus
north_american_leaders = [
    {"Name": "Platinum Group Metals", "Country": "Canada", "Ticker": "PLG", "tv_ticker": "PLG", "Stock exchange": "NYSE", "stock_exchange_tv": "NYSE"},
    {"Name": "Platinum Group Metals", "Country": "Canada", "Ticker": "PTM.TO", "tv_ticker": "PTM.TO", "Stock exchange": "TSX", "stock_exchange_tv": "TSX"},
    {"Name": "Eastern Platinum", "Country": "Canada", "Ticker": "ELR.TO", "tv_ticker": "ELR.TO", "Stock exchange": "TSX", "stock_exchange_tv": "TSX"},
    {"Name": "Lifezone Metals (recycling)", "Country": "USA", "Ticker": "LZM", "tv_ticker": "LZM", "Stock exchange": "NYSE", "stock_exchange_tv": "NYSE"},
    {"Name": "Bravo Mining (Luanga PGM)", "Country": "Canada", "Ticker": "BRVO", "tv_ticker": "BRVO", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSX.V"},
    {"Name": "Generation Mining (Marathon)", "Country": "Canada", "Ticker": "GENM.TO", "tv_ticker": "GENM.TO", "Stock exchange": "TSX", "stock_exchange_tv": "TSX"},
    {"Name": "Clean Air Metals", "Country": "Canada", "Ticker": "CLRMF", "tv_ticker": "CLRMF", "Stock exchange": "OTC", "stock_exchange_tv": "OTC"},
]

# Column 3: Palladium & Developers
global_market_leaders = [
    {"Name": "New Age Metals", "Country": "Canada", "Ticker": "NAM.V", "tv_ticker": "NAM.V", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSX.V"},
    {"Name": "Chalice Mining", "Country": "Australia", "Ticker": "CHN.AX", "tv_ticker": "CHN.AX", "Stock exchange": "ASX", "stock_exchange_tv": "ASX"},
    {"Name": "Zimplats Holdings", "Country": "Australia", "Ticker": "ZIM.AX", "tv_ticker": "ZIM.AX", "Stock exchange": "ASX", "stock_exchange_tv": "ASX"},
    {"Name": "Podium Minerals", "Country": "Australia", "Ticker": "POD.AX", "tv_ticker": "POD.AX", "Stock exchange": "ASX", "stock_exchange_tv": "ASX"},
    {"Name": "Southern Palladium", "Country": "Australia", "Ticker": "SPD.AX", "tv_ticker": "SPD.AX", "Stock exchange": "ASX", "stock_exchange_tv": "ASX"},
    {"Name": "Aberdeen Palladium ETF", "Country": "USA", "Ticker": "PALL", "tv_ticker": "PALL", "Stock exchange": "NYSE", "stock_exchange_tv": "NYSE"},
    {"Name": "ValOre Metals", "Country": "Canada", "Ticker": "VO.V", "tv_ticker": "VO.V", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSX.V"},
]

# Combine all stocks for processing
most_followed_stocks = most_watched + north_american_leaders + global_market_leaders


def get_yahoo_ticker(ticker, exchange):
    """
    Get the correct Yahoo Finance ticker using custom mappings and exchange suffixes.
    """
    # First check if there's a custom mapping
    if ticker in custom_mappings:
        return custom_mappings[ticker]
    
    # If no custom mapping, use exchange mapping
    base_ticker = ticker.split('.')[0]  # Remove any existing suffix
    
    # Map exchange to suffix
    suffix = exchange_mappings.get(exchange, '')
    
    return f"{base_ticker}{suffix}"


def process_stock_data(cursor, connection, stockdata):
    """
    Inserts or updates a single stock data into the database using the upsert function.
    """
    print("DOne 3")
    try:
        insert_most_followed_stock(
            cursor=cursor,
            connection=connection,
            name=stockdata.get("name"),
            ticker=stockdata.get("ticker"),
            open_price=stockdata.get("open_price"),
            close_price=stockdata.get("close_price"),
            intraday_percentage=stockdata.get("intraday_percentage"),
            current_price=stockdata.get("current_price"),
            intraday_change=stockdata.get("intraday_change"),
            seven_day_change=stockdata.get("seven_day_change"),
            seven_day_percentage=stockdata.get("seven_day_percentage"),
            volume=stockdata.get("volume"),
            country=stockdata.get("country"),
            stock_exchange=stockdata.get("stock_exchange"),
            stock_type=stockdata.get("stocks_type"),
        )
    except Exception as e:
        print(f"Error processing stock data for {stockdata.get('ticker')}: {e}")


def calculate_percentage_change(start, end):
    """Calculate percentage change between two values."""
    if start and end and start != 0:
        return ((end - start) / start) * 100
    return None

stock_data = []

def get_stock_data_from_yfinance(ticker):
    """Get stock data using yfinance library."""
    try:
        # Let yfinance handle the session - don't pass custom session
        data = yf.Ticker(ticker)
        
        # Get current market data
        current_info = data.info
        
        # Get historical data
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)  # 7-day range
        hist = data.history(start=start_date, end=end_date)
        
        if hist.empty:
            print(f"No historical data available for {ticker}")
            return None
        
        # Extract data
        open_price = hist['Open'].iloc[-1] if 'Open' in hist.columns and len(hist['Open']) > 0 else None
        close_price = hist['Close'].iloc[-1] if 'Close' in hist.columns and len(hist['Close']) > 0 else None
        current_price = close_price  # Use close price as current price
        
        first_close = hist['Close'].iloc[0] if 'Close' in hist.columns and len(hist['Close']) > 0 else None
        volume = hist['Volume'].iloc[-1] if 'Volume' in hist.columns and len(hist['Volume']) > 0 else None
        
        # Calculate changes
        intraday_change = current_price - open_price if open_price and current_price else None
        intraday_percentage = calculate_percentage_change(open_price, current_price)
        seven_day_change = current_price - first_close if first_close and current_price else None
        seven_day_percentage = calculate_percentage_change(first_close, current_price)
        
        return {
            "price": current_price,
            "open_price": open_price,
            "close_price": close_price,
            "intraday_change": intraday_change,
            "intraday_percentage": intraday_percentage,
            "seven_day_change": seven_day_change,
            "seven_day_percentage": seven_day_percentage,
            "volume": volume
        }
        
    except Exception as e:
        print(f"Error getting data for {ticker}: {e}")
        return None


def process_stock_category(cursor, connection, stocks, category_name):
    global stock_data
    for stock in stocks:
        ticker = stock["Ticker"]
        exchange = stock["Stock exchange"]
        
        # Get the correct Yahoo Finance ticker
        yahoo_ticker = get_yahoo_ticker(ticker, exchange)
        
        try:
            # Get stock data from yfinance using the mapped ticker
            stock_info_data = get_stock_data_from_yfinance(yahoo_ticker)
            
            if stock_info_data:
                stock_info = {
                    "name": stock["Name"],
                    "ticker": stock["Ticker"],
                    "open_price": round(stock_info_data["open_price"], 2) if stock_info_data["open_price"] else None,
                    "close_price": stock_info_data["close_price"] if stock_info_data["close_price"] else None,
                    "current_price": round(stock_info_data["price"], 2) if stock_info_data["price"] else None,
                    "intraday_change": round(stock_info_data["intraday_change"], 2) if stock_info_data["intraday_change"] else None,
                    "intraday_percentage": round(stock_info_data["intraday_percentage"], 2) if stock_info_data["intraday_percentage"] else None,
                    "seven_day_change": round(stock_info_data["seven_day_change"], 2) if stock_info_data["seven_day_change"] else None,
                    "seven_day_percentage": round(stock_info_data["seven_day_percentage"], 2) if stock_info_data["seven_day_percentage"] else None,
                    "volume": stock_info_data["volume"],
                    "country": stock["Country"],
                    "stock_exchange": stock["Stock exchange"],
                    "stocks_type": category_name
                }

                process_stock_data(cursor, connection, stock_info)
                stock_data.append(stock_info)
            else:
                print(f"No data available for {yahoo_ticker} (original: {ticker})")
        except Exception as e:
            print(f"Error processing stock {stock['Name']} ({yahoo_ticker}): {str(e)}")

def get_most_followed_data():
    # Get database connection
    connection, cursor = get_curser()
    
    try:
        # Process all categories
        process_stock_category(cursor, connection, most_watched, "most_watched")
        process_stock_category(cursor, connection, north_american_leaders, "north_american_leaders")
        process_stock_category(cursor, connection, global_market_leaders, "global_market_leaders")

        print("Scraped Data:")
        print(stock_data)

        return stock_data
    
    finally:
        # Close database connection
        cursor.close()
        connection.close()
