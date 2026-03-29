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
    'TLO': 'TLO.TO',
    'VALE': 'VALE',
    'PNPN': 'PNPN.V',
    'CNC': 'CNC.V',
    'FPX': 'FPX.V',
    'S': 'S.TO',       # Sherritt International
    'NICX': 'NICX.V',
    'LZM': 'LZM',
    'IGO': 'IGO.AX',
    'NICU': 'NICU.V',
    'RNC': 'RNC.V',
    'NIC': 'NIC.V',
    'SRL': 'SRL.V',
    'FAN': 'FAN.V',
    'NEXM': 'NEXM.V',
    'PMI': 'PMI.V',
    'GRDM': 'GRDM.V',
    'EVNI': 'EVNI.V',
    'MINE': 'MINE.V',
    'PDCO': 'PDCO.V',
    'SAM': 'SAM.V',
    'MNS': 'MNS.V',
    'SHL': 'SHL.V',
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

# Column 1: Global Nickel Producers & Major Developers
most_watched = [
    {"Name": "Talon Metals", "Country": "Canada", "Ticker": "TLO", "tv_ticker": "TLO", "Stock exchange": "TSX", "stock_exchange_tv": "TSX"},
    {"Name": "Vale SA", "Country": "Brazil", "Ticker": "VALE", "tv_ticker": "VALE", "Stock exchange": "NYSE", "stock_exchange_tv": "NYSE"},
    {"Name": "Power Metallic Mines", "Country": "Canada", "Ticker": "PNPN", "tv_ticker": "PNPN", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "Canada Nickel", "Country": "Canada", "Ticker": "CNC", "tv_ticker": "CNC", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "FPX Nickel", "Country": "Canada", "Ticker": "FPX", "tv_ticker": "FPX", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "Sherritt International", "Country": "Canada", "Ticker": "S", "tv_ticker": "S", "Stock exchange": "TSX", "stock_exchange_tv": "TSX"},
    {"Name": "Nickel 28 Capital", "Country": "Canada", "Ticker": "NICX", "tv_ticker": "NICX", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "Lifezone Metals", "Country": "United States", "Ticker": "LZM", "tv_ticker": "LZM", "Stock exchange": "NYSE", "stock_exchange_tv": "NYSE"},
    {"Name": "IGO Limited", "Country": "Australia", "Ticker": "IGO", "tv_ticker": "IGO", "Stock exchange": "ASX", "stock_exchange_tv": "ASX"},
    {"Name": "Magna Mining", "Country": "Canada", "Ticker": "NICU", "tv_ticker": "NICU", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
]

# Column 2: North American Developers
north_american_leaders = [
    {"Name": "Talon Metals", "Country": "Canada", "Ticker": "TLO", "tv_ticker": "TLO", "Stock exchange": "TSX", "stock_exchange_tv": "TSX"},
    {"Name": "Canada Nickel", "Country": "Canada", "Ticker": "CNC", "tv_ticker": "CNC", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "FPX Nickel", "Country": "Canada", "Ticker": "FPX", "tv_ticker": "FPX", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "Magna Mining", "Country": "Canada", "Ticker": "NICU", "tv_ticker": "NICU", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "Royal Nickel", "Country": "Canada", "Ticker": "RNC", "tv_ticker": "RNC", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "Nickel Creek Platinum", "Country": "Canada", "Ticker": "NIC", "tv_ticker": "NIC", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "Stillwater Critical Minerals", "Country": "Canada", "Ticker": "SRL", "tv_ticker": "SRL", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "First Atlantic Nickel", "Country": "Canada", "Ticker": "FAN", "tv_ticker": "FAN", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "NexMetals Mining", "Country": "Canada", "Ticker": "NEXM", "tv_ticker": "NEXM", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "Nickel 28 Capital", "Country": "Canada", "Ticker": "NICX", "tv_ticker": "NICX", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
]

# Column 3: Explorer Discoveries
global_market_leaders = [
    {"Name": "Perseverance Metals", "Country": "Canada", "Ticker": "PMI", "tv_ticker": "PMI", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "Power Metallic Mines", "Country": "Canada", "Ticker": "PNPN", "tv_ticker": "PNPN", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "Grid Metals", "Country": "Canada", "Ticker": "GRDM", "tv_ticker": "GRDM", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "EV Nickel", "Country": "Canada", "Ticker": "EVNI", "tv_ticker": "EVNI", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "Inomin Mines", "Country": "Canada", "Ticker": "MINE", "tv_ticker": "MINE", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "Palladium One Mining", "Country": "Canada", "Ticker": "PDCO", "tv_ticker": "PDCO", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "Sama Resources", "Country": "Canada", "Ticker": "SAM", "tv_ticker": "SAM", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "First Atlantic Nickel", "Country": "Canada", "Ticker": "FAN", "tv_ticker": "FAN", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "Manitsog Mineral Resources", "Country": "Canada", "Ticker": "MNS", "tv_ticker": "MNS", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
    {"Name": "Homeland Nickel", "Country": "Canada", "Ticker": "SHL", "tv_ticker": "SHL", "Stock exchange": "TSX.V", "stock_exchange_tv": "TSXV"},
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
