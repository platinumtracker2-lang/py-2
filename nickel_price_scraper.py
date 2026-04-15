#!/usr/bin/env python3
"""
Gold Price Scraper
Scrapes real-time gold prices from Trading Economics using requests.
Stores data in api_app_cmecopperspot table with globex_code = 'GOLD_USD'.
"""

import requests
from bs4 import BeautifulSoup
import logging
import re
from datetime import datetime
from database_config import get_curser
from database_operations import insert_nickel_price


def scrape_gold_price():
    """
    Scrape gold price data from Trading Economics.
    Returns a dict with price, change, percent change, currency, unit, source.
    """
    url = "https://tradingeconomics.com/commodity/gold"

    headers = {
        'User-Agent': (
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
            'AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/120.0.0.0 Safari/537.36'
        ),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Connection': 'keep-alive',
    }

    try:
        logging.info("Fetching Trading Economics gold page...")
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        logging.info("Page fetched successfully")

        soup = BeautifulSoup(response.content, 'html.parser')
        page_text = soup.get_text()

        gold_data = None

        # Strategy 1: Parse the descriptive sentence pattern
        pattern_up = r'Gold\s+(?:rose|increased)\s+to\s+([\d,]+(?:\.\d+)?)\s+USD.*?up\s+([\d.]+)%\s+from the previous day'
        pattern_down = r'Gold\s+(?:fell|dropped|declined)\s+to\s+([\d,]+(?:\.\d+)?)\s+USD.*?down\s+([\d.]+)%\s+from the previous day'

        for pattern, direction in [(pattern_up, 1), (pattern_down, -1)]:
            match = re.search(pattern, page_text, re.IGNORECASE)
            if match:
                try:
                    price = float(match.group(1).replace(',', ''))
                    change_pct = float(match.group(2)) * direction
                    previous_price = price / (1 + change_pct / 100)
                    price_change = price - previous_price

                    gold_data = {
                        'price': price,
                        'previous_price': round(previous_price, 2),
                        'price_change': round(price_change, 2),
                        'price_change_percent': round(change_pct, 4),
                        'currency': 'USD',
                        'unit': 'USD/Troy Oz',
                        'scraped_at': datetime.now(),
                        'source': 'Trading Economics',
                    }
                    logging.info(f"Found gold price via text pattern: {price} USD/Troy Oz ({change_pct:+.2f}%)")
                    break
                except (ValueError, ZeroDivisionError) as e:
                    logging.error(f"Error calculating price change: {e}")

        # Strategy 2: Parse the Actual/Previous table values
        if not gold_data:
            try:
                tables = soup.find_all('table')
                for table in tables:
                    for row in table.find_all('tr'):
                        cells = [td.get_text(strip=True) for td in row.find_all('td')]
                        numbers = []
                        for cell in cells:
                            nums = re.findall(r'([\d,]+(?:\.\d+)?)', cell)
                            for n in nums:
                                try:
                                    val = float(n.replace(',', ''))
                                    # Reasonable gold price range: 1000 – 5000 USD/oz
                                    if 1000 <= val <= 5000:
                                        numbers.append(val)
                                except ValueError:
                                    pass
                        if len(numbers) >= 2:
                            price = numbers[0]
                            previous_price = numbers[1]
                            price_change = price - previous_price
                            change_pct = (price_change / previous_price * 100) if previous_price else 0

                            gold_data = {
                                'price': price,
                                'previous_price': previous_price,
                                'price_change': round(price_change, 2),
                                'price_change_percent': round(change_pct, 4),
                                'currency': 'USD',
                                'unit': 'USD/Troy Oz',
                                'scraped_at': datetime.now(),
                                'source': 'Trading Economics',
                            }
                            logging.info(f"Found gold price via table: {price} USD/Troy Oz (prev: {previous_price})")
                            break
                    if gold_data:
                        break
            except Exception as e:
                logging.error(f"Error in table parsing strategy: {e}")

        # Strategy 3: Fallback — find any standalone price in page text
        if not gold_data:
            fallback_patterns = [
                r'([\d,]+(?:\.\d+)?)\s+USD/Troy',
                r'Actual["\s:,]+([\d,]+(?:\.\d+)?)',
            ]
            for pattern in fallback_patterns:
                matches = re.findall(pattern, page_text, re.IGNORECASE)
                for m in matches:
                    try:
                        price = float(m.replace(',', ''))
                        if 1000 <= price <= 5000:
                            gold_data = {
                                'price': price,
                                'previous_price': price,
                                'price_change': 0.0,
                                'price_change_percent': 0.0,
                                'currency': 'USD',
                                'unit': 'USD/Troy Oz',
                                'scraped_at': datetime.now(),
                                'source': 'Trading Economics (fallback)',
                            }
                            logging.info(f"Found gold price via fallback: {price} USD/Troy Oz")
                            break
                    except ValueError:
                        pass
                if gold_data:
                    break

        if not gold_data:
            logging.error("Could not scrape gold price from Trading Economics")
            return None

        return gold_data

    except requests.exceptions.RequestException as e:
        logging.error(f"HTTP error fetching gold price page: {e}")
        return None
    except Exception as e:
        logging.error(f"Unexpected error in gold price scraper: {e}")
        return None


def main():
    """Scrape gold price and store in database"""
    logging.info("Starting Gold Price Scraper")

    connection, cursor = None, None
    try:
        connection, cursor = get_curser()
        logging.info("Connected to database")

        gold_data = scrape_gold_price()

        if not gold_data:
            logging.error("No gold price data scraped — skipping DB insert")
            return

        insert_nickel_price(cursor, connection, gold_data)
        logging.info(
            f"Gold price inserted: {gold_data['price']} {gold_data['unit']} "
            f"({gold_data['price_change_percent']:+.4f}%)"
        )

    except Exception as e:
        logging.error(f"Error in gold price scraper main: {e}")
        raise
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
        logging.info("Database connection closed")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
    )
    main()
    """
    Scrape nickel price data from Trading Economics.
    Returns a dict with price, change, percent change, currency, unit, source.
    """
    url = "https://tradingeconomics.com/commodity/nickel"

    headers = {
        'User-Agent': (
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
            'AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/120.0.0.0 Safari/537.36'
        ),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Connection': 'keep-alive',
    }

    try:
        logging.info("Fetching Trading Economics nickel page...")
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        logging.info("Page fetched successfully")

        soup = BeautifulSoup(response.content, 'html.parser')
        page_text = soup.get_text()

        nickel_data = None

        # Strategy 1: Parse the descriptive sentence pattern
        # e.g. "Nickel rose to 17,215 USD/T on March 27, 2026, up 0.29% from the previous day"
        pattern_up = r'Nickel\s+(?:rose|increased)\s+to\s+([\d,]+(?:\.\d+)?)\s+USD/T.*?up\s+([\d.]+)%\s+from the previous day'
        pattern_down = r'Nickel\s+(?:fell|dropped|declined)\s+to\s+([\d,]+(?:\.\d+)?)\s+USD/T.*?down\s+([\d.]+)%\s+from the previous day'

        for pattern, direction in [(pattern_up, 1), (pattern_down, -1)]:
            match = re.search(pattern, page_text, re.IGNORECASE)
            if match:
                try:
                    price = float(match.group(1).replace(',', ''))
                    change_pct = float(match.group(2)) * direction
                    previous_price = price / (1 + change_pct / 100)
                    price_change = price - previous_price

                    nickel_data = {
                        'price': price,
                        'previous_price': round(previous_price, 2),
                        'price_change': round(price_change, 2),
                        'price_change_percent': round(change_pct, 4),
                        'currency': 'USD',
                        'unit': 'USD/MT',
                        'scraped_at': datetime.now(),
                        'source': 'Trading Economics',
                    }
                    logging.info(
                        f"Found nickel price via text pattern: "
                        f"{price} USD/MT ({change_pct:+.2f}%)"
                    )
                    break
                except (ValueError, ZeroDivisionError) as e:
                    logging.error(f"Error calculating price change: {e}")

        # Strategy 2: Parse the Actual/Previous table values
        if not nickel_data:
            try:
                tables = soup.find_all('table')
                for table in tables:
                    for row in table.find_all('tr'):
                        cells = [td.get_text(strip=True) for td in row.find_all('td')]
                        numbers = []
                        for cell in cells:
                            nums = re.findall(r'([\d,]+(?:\.\d+)?)', cell)
                            for n in nums:
                                try:
                                    val = float(n.replace(',', ''))
                                    # Reasonable LME nickel range: 5,000 – 100,000 USD/MT
                                    if 5000 <= val <= 100000:
                                        numbers.append(val)
                                except ValueError:
                                    pass
                        if len(numbers) >= 2:
                            price = numbers[0]
                            previous_price = numbers[1]
                            price_change = price - previous_price
                            change_pct = (price_change / previous_price * 100) if previous_price else 0

                            nickel_data = {
                                'price': price,
                                'previous_price': previous_price,
                                'price_change': round(price_change, 2),
                                'price_change_percent': round(change_pct, 4),
                                'currency': 'USD',
                                'unit': 'USD/MT',
                                'scraped_at': datetime.now(),
                                'source': 'Trading Economics',
                            }
                            logging.info(
                                f"Found nickel price via table: "
                                f"{price} USD/MT (prev: {previous_price})"
                            )
                            break
                    if nickel_data:
                        break
            except Exception as e:
                logging.error(f"Error in table parsing strategy: {e}")

        # Strategy 3: Fallback — find any standalone USD/MT price in page text
        if not nickel_data:
            fallback_patterns = [
                r'([\d,]+(?:\.\d+)?)\s+USD/MT',
                r'([\d,]+(?:\.\d+)?)\s+USD/T',
                r'Actual["\s:,]+([\d,]+(?:\.\d+)?)',
            ]
            for pattern in fallback_patterns:
                matches = re.findall(pattern, page_text, re.IGNORECASE)
                for m in matches:
                    try:
                        price = float(m.replace(',', ''))
                        if 5000 <= price <= 100000:
                            nickel_data = {
                                'price': price,
                                'previous_price': price,
                                'price_change': 0.0,
                                'price_change_percent': 0.0,
                                'currency': 'USD',
                                'unit': 'USD/MT',
                                'scraped_at': datetime.now(),
                                'source': 'Trading Economics (fallback)',
                            }
                            logging.info(f"Found nickel price via fallback: {price} USD/MT")
                            break
                    except ValueError:
                        pass
                if nickel_data:
                    break

        if not nickel_data:
            logging.error("Could not scrape nickel price from Trading Economics")
            return None

        return nickel_data

    except requests.exceptions.RequestException as e:
        logging.error(f"HTTP error fetching nickel price page: {e}")
        return None
    except Exception as e:
        logging.error(f"Unexpected error in nickel price scraper: {e}")
        return None


def main():
    """Scrape nickel price and store in database"""
    logging.info("Starting Nickel Price Scraper")

    connection, cursor = None, None
    try:
        connection, cursor = get_curser()
        logging.info("Connected to database")

        nickel_data = scrape_nickel_price()

        if not nickel_data:
            logging.error("No nickel price data scraped — skipping DB insert")
            return

        insert_nickel_price(cursor, connection, nickel_data)
        logging.info(
            f"Nickel price inserted: {nickel_data['price']} {nickel_data['unit']} "
            f"({nickel_data['price_change_percent']:+.4f}%)"
        )

    except Exception as e:
        logging.error(f"Error in nickel price scraper main: {e}")
        raise
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
        logging.info("Database connection closed")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
    )
    main()
