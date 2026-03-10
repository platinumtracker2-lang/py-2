#!/usr/bin/env python3
"""
Lithium Price Scraper - Process 3
Scrapes real-time lithium carbonate prices from Trading Economics using Selenium WebDriver
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import logging
import re
import time
from datetime import datetime
from database_config import get_curser
from database_operations import insert_lithium_price

def setup_chrome_driver():
    """Setup Chrome WebDriver with appropriate options"""
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
    
    # For Docker environment
    chrome_options.add_argument("--remote-debugging-port=9222")
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--disable-plugins")
    chrome_options.add_argument("--disable-images")
    
    try:
        driver = webdriver.Chrome(options=chrome_options)
        return driver
    except Exception as e:
        logging.error(f"❌ Failed to setup Chrome driver: {e}")
        return None

def scrape_lithium_price_selenium():
    """Scrape lithium price data from Trading Economics website using Selenium"""
    url = "https://tradingeconomics.com/commodity/lithium"
    driver = None
    
    try:
        logging.info("🚀 Setting up Chrome WebDriver...")
        driver = setup_chrome_driver()
        if not driver:
            return None
        
        logging.info(f"🌐 Navigating to Trading Economics lithium page...")
        driver.get(url)
        
        # Wait for page to load
        wait = WebDriverWait(driver, 30)
        
        # Wait for the main content to load
        try:
            wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
            logging.info("✅ Page loaded successfully")
        except TimeoutException:
            logging.error("❌ Timeout waiting for page to load")
            return None
        
        # Add wait time for JavaScript to load
        logging.info("⏳ Waiting for JavaScript to load...")
        time.sleep(5)
        
        # Try multiple strategies to find the data
        lithium_data = None
        
        # Strategy 1: Look for the actual price value in the table
        try:
            # Look for table rows with price data
            rows = driver.find_elements(By.CSS_SELECTOR, "tr, .table-row, [class*='row']")
            
            for row in rows:
                text = row.text.lower()
                if 'actual' in text or 'previous' in text:
                    # Try to extract numbers from this row
                    numbers = re.findall(r'(\d+(?:,\d+)*(?:\.\d+)?)', row.text)
                    if numbers:
                        try:
                            # Parse the actual price (first number)
                            actual_price = float(numbers[0].replace(',', ''))
                            previous_price = float(numbers[1].replace(',', '')) if len(numbers) > 1 else actual_price
                            
                            # Calculate change
                            price_change = actual_price - previous_price
                            price_change_percent = (price_change / previous_price * 100) if previous_price != 0 else 0
                            
                            lithium_data = {
                                'price': actual_price,
                                'previous_price': previous_price,
                                'price_change': price_change,
                                'price_change_percent': price_change_percent,
                                'currency': 'CNY',
                                'unit': 'CNY/T',
                                'scraped_at': datetime.now(),
                                'source': 'Trading Economics'
                            }
                            logging.info(f"✅ Found lithium price via table: {actual_price} CNY/T")
                            break
                        except (ValueError, IndexError) as e:
                            logging.debug(f"Could not parse numbers from row: {e}")
                            continue
                            
        except Exception as e:
            logging.error(f"❌ Error in table strategy: {e}")
        
        # Strategy 2: Parse page source for price patterns
        if not lithium_data:
            try:
                page_text = driver.page_source
                logging.info("🔍 Analyzing page source for lithium price patterns...")
                
                # Look for price patterns - Trading Economics shows prices like "158,500" or "158500"
                price_patterns = [
                    r'Actual["\s:]+(\d+(?:,\d+)*(?:\.\d+)?)',
                    r'(\d{5,7}(?:,\d+)*(?:\.\d+)?)\s*CNY',
                    r'rose to\s+(\d+(?:,\d+)*(?:\.\d+)?)\s+CNY',
                    r'trade at\s+(\d+(?:,\d+)*(?:\.\d+)?)\s+CNY',
                ]
                
                for pattern in price_patterns:
                    matches = re.findall(pattern, page_text, re.IGNORECASE)
                    if matches:
                        for price_str in matches:
                            try:
                                price = float(price_str.replace(',', ''))
                                # Reasonable lithium price range (CNY/T)
                                if 50000 <= price <= 6000000:
                                    lithium_data = {
                                        'price': price,
                                        'previous_price': price,
                                        'price_change': 0.0,
                                        'price_change_percent': 0.0,
                                        'currency': 'CNY',
                                        'unit': 'CNY/T',
                                        'scraped_at': datetime.now(),
                                        'source': 'Trading Economics (Text Parse)'
                                    }
                                    logging.info(f"✅ Found price via text parsing: {price} CNY/T")
                                    break
                            except ValueError:
                                continue
                        if lithium_data:
                            break
                            
            except Exception as e:
                logging.error(f"❌ Error in text parsing strategy: {e}")
        
        # If no real data found, return None
        if not lithium_data:
            logging.error("❌ Could not scrape real data from Trading Economics website")
            return None
        
        return lithium_data
        
    except Exception as e:
        logging.error(f"❌ Error in Selenium scraper: {e}")
        return None
    
    finally:
        if driver:
            driver.quit()
            logging.info("✅ WebDriver closed")

def main():
    """Main function to scrape and store lithium price data using Selenium"""
    logging.info("🚀 Starting Lithium Price Selenium Scraper")
    
    try:
        # Get database connection
        connection, cursor = get_curser()
        logging.info("✅ Connected to database")
        
        # Scrape lithium data
        lithium_data = scrape_lithium_price_selenium()
        
        if not lithium_data:
            logging.error("❌ No real lithium data could be scraped from Trading Economics website")
            logging.error("❌ Skipping database insertion - only real data allowed")
            return
        
        # Insert data into database
        insert_lithium_price(cursor, connection, lithium_data)
        logging.info("✅ Lithium price data inserted into database")
        
        logging.info(f"🎉 Lithium price scraping completed: {lithium_data['price']} {lithium_data['unit']} ({lithium_data['price_change']:+.2f}, {lithium_data['price_change_percent']:+.2f}%)")
        
    except Exception as e:
        logging.error(f"❌ Error in Lithium price scraper: {e}")
        raise
    
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'connection' in locals():
            connection.close()
        logging.info("✅ Database connection closed")

if __name__ == "__main__":
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler()
        ]
    )
    main()
