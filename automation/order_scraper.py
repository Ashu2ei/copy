# order_scraper.py
import asyncio
from datetime import datetime
import time
import os

class OrderScraper:
    def __init__(self, fms_app):
        self.fms_app = fms_app
        #self.runner = Runner(self.fms_app)


    async def get_all_orders(page, selector):
        try:
            previous_count = 0

            while True:
                # Scroll to bottom
                await page.evaluate("""
                    () => {
                        window.scrollTo(0, document.body.scrollHeight);
                    }
                """)

                # Wait for lazy loading
                await page.wait_for_timeout(2000)

                # Get current orders
                orders = await page.query_selector_all(selector)
                current_count = len(orders)

                print(f"Orders loaded: {current_count}")

                # Stop if no new orders loaded
                if current_count == previous_count:
                    break

                previous_count = current_count

            return orders
        except Exception as error:
            return error
    
    async def extract_order_urls(self, all_orders):
        """Extract order URLs from order elements"""
        order_urls = []
        for idx, order_element in enumerate(all_orders):
            try:
                href = await order_element.get_attribute('href')
                if href and '/order_details?' in href:
                    # Extract order ID from URL
                    import urllib.parse
                    parsed = urllib.parse.urlparse(href)
                    query_params = urllib.parse.parse_qs(parsed.query)
                    order_id = query_params.get('order_id', [f'order_{idx}'])[0]
                    
                    order_urls.append({
                        'index': idx,
                        'href': href,
                        'order_id': order_id,
                        'full_url': f"https://www.flipkart.com{href}"
                    })
            except Exception as e:
                # Fallback for failed extraction
                order_urls.append({
                    'index': idx,
                    'href': f'#order_{idx}',
                    'order_id': f'order_{idx}',
                    'full_url': None
                })
        
        return order_urls
    
    async def get_supercoin_balance(self, page, account):
        """Quick SuperCoin balance check - adds ~2-3 seconds"""
        try:
            # Go to SuperCoin page
            await page.goto("https://www.flipkart.com/supercoin", wait_until='domcontentloaded')
            await asyncio.sleep(0.5)  # Minimal wait
            
            # Wait for balance to load
            try:
                await page.wait_for_selector('.eBmt3x', timeout=3000)
            except:
                # Try alternative selector
                await page.wait_for_selector('div[class*="eBmt3x"]', timeout=2000)
            
            # Extract balance
            balance_element = await page.query_selector('.eBmt3x')
            if balance_element:
                balance_text = await balance_element.text_content()
                balance = balance_text.strip()
            else:
                balance = "0"
            
            self.fms_app.log_message(f"💰 {account['id']}: SuperCoin Balance = {balance}")
            return balance
            
        except Exception as e:
            self.fms_app.log_message(f"⚠️ Could not fetch SuperCoin balance: {str(e)}")
            return "0"
        
    
    async def scroll_to_load_all_otp(self, page, account):
        """
        Scrolls all orders and returns ONLY orders
        whose delivery text contains 'Arriving today'
        """
        try:
            all_loaded_orders = []
            last_count = 0
            max_scroll_attempts = 8
            scroll_attempt = 0
            no_change_count = 0

            # Initial stabilization wait
            await asyncio.sleep(0.5)

            # ------------------ SCROLL LOOP ------------------
            while scroll_attempt < max_scroll_attempts and no_change_count < 3:
                scroll_attempt += 1

                await page.evaluate(
                    "() => window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' })"
                )

                await asyncio.sleep(0.8 if scroll_attempt <= 3 else 0.4)

                current_orders = await page.query_selector_all("a.kok32b")
                current_count = len(current_orders)

                if current_count > last_count:
                    all_loaded_orders = current_orders
                    no_change_count = 0
                    # self.fms_app.log_message(
                    #     f"📊 {account['id']}: Loaded {current_count} orders..."
                    # )
                else:
                    no_change_count += 1
                    if no_change_count == 1:
                        await page.evaluate(
                            "() => window.scrollTo(0, document.body.scrollHeight + 500)"
                        )
                        await asyncio.sleep(0.3)

                last_count = current_count

            # Final settle
            await asyncio.sleep(1.0)

            if not all_loaded_orders:
                return [], []

            # ------------------ OTP FILTER (DOM SAFE) ------------------
            orders_arriving_today = []

            for order in all_loaded_orders:
                try:
                    # 🔑 IMPORTANT: delivery span scoped INSIDE order card
                    delivery_span = await order.query_selector(
                        "xpath=.//span[contains(@class,'sNKed5')]"
                    )

                    if not delivery_span:
                        continue

                    delivery_text = (await delivery_span.text_content()).strip()

                    if "arriving today" in delivery_text.lower():
                        href = await order.get_attribute("href")
                        if not href:
                            continue
                        orders_arriving_today.append(order)

                except Exception as e:
                    self.fms_app.log_message(
                        f"⚠️ OTP scan error for {account['id']}: {e}"
                    )

            return orders_arriving_today, []

        except Exception as error:
            self.fms_app.log_message(
                f"❌ {account['id']}: Scroll OTP error: {error}"
            )
            return [], []

                    
    # async def scroll_to_load_all_orders(self, page, account):
    #     """Optimized scroll method to load all orders (no filtering)"""
    #     try:
    #         all_loaded_orders = []
    #         last_count = 0
    #         max_scroll_attempts = 8
    #         scroll_attempt = 0
    #         no_change_count = 0
            
    #         # Initial wait for page to stabilize
    #         await asyncio.sleep(0.5)
            
    #         while scroll_attempt < max_scroll_attempts and no_change_count < 3:
    #             scroll_attempt += 1
                
    #             # Scroll to bottom
    #             await page.evaluate('''() => {
    #                 window.scrollTo({
    #                     top: document.body.scrollHeight,
    #                     behavior: 'smooth'
    #                 });
    #             }''')
                
    #             # Optimized wait
    #             if scroll_attempt <= 3:
    #                 await asyncio.sleep(0.8)
    #             else:
    #                 await asyncio.sleep(0.4)
                
    #             # Get current orders
    #             current_orders = await page.query_selector_all('a.kok32b')
    #             current_count = len(current_orders)
                
    #             # Check if new orders loaded
    #             if current_count > last_count:
    #                 all_loaded_orders = current_orders
    #                 no_change_count = 0
    #                 self.fms_app.log_message(f"📊 {account['id']}: Loaded {current_count} orders...")
    #             else:
    #                 no_change_count += 1
    #                 # Try one more aggressive scroll if no change
    #                 if no_change_count == 1:
    #                     await page.evaluate('''() => {
    #                         window.scrollTo(0, document.body.scrollHeight + 500);
    #                     }''')
    #                     await asyncio.sleep(0.3)
                
    #             last_count = current_count
                
    #             # Early exit if we've loaded a lot and no change
    #             if current_count >= 50 and no_change_count >= 2:
    #                 break
            
    #         # Final check for any new content
    #         await page.evaluate('''() => {
    #             window.scrollTo(0, document.body.scrollHeight);
    #         }''')
    #         await asyncio.sleep(0.3)
            
    #         # Get final orders
    #         final_orders = await page.query_selector_all('a.kok32b')
    #         final_count = len(final_orders)
            
    #         if final_count > len(all_loaded_orders):
    #             all_loaded_orders = final_orders
    #             self.fms_app.log_message(f"📊 {account['id']}: Final load: {final_count} orders")
            
    #         # Return ALL loaded orders without filtering
    #         self.fms_app.log_message(f"✅ {account['id']}: Loaded {len(all_loaded_orders)} total orders")
    #         return all_loaded_orders, []
            
    #     except Exception as error:
    #         self.fms_app.log_message(f"❌ {account['id']}: Scroll error: {str(error)}")
    #         return [], []



    #############################  WORKING##########################
    
    # async def scroll_to_load_all_orders(self, page, account, from_date):
    #     """Optimized scroll method to load all orders with date filtering"""
    #     try:
    #         breakpoint()
    #         all_loaded_orders = []
    #         last_count = 0
    #         max_scroll_attempts = 8  # Reduced from 10
    #         scroll_attempt = 0
    #         no_change_count = 0  # Track consecutive no-change scrolls
            
    #         # Parse target date if provided
    #         target_formatted = None
    #         if from_date:
    #             target_date_obj = datetime.strptime(from_date, '%Y-%m-%d')
    #             target_month = target_date_obj.strftime('%b')
    #             target_day = str(target_date_obj.day)
    #             target_formatted = f"{target_month} {target_day}"
            
    #         # Initial wait for page to stabilize
    #         await asyncio.sleep(0.5)
            
    #         while scroll_attempt < max_scroll_attempts and no_change_count < 3:
    #             scroll_attempt += 1
                
    #             # Scroll to bottom
    #             await page.evaluate('''() => {
    #                 window.scrollTo({
    #                     top: document.body.scrollHeight,
    #                     behavior: 'smooth'
    #                 });
    #             }''')
                
    #             # Optimized wait: shorter for later attempts
    #             if scroll_attempt <= 3:
    #                 await asyncio.sleep(0.8)  # First 3 scrolls need more time
    #             else:
    #                 await asyncio.sleep(0.4)  # Later scrolls faster
                
    #             # Get current orders
    #             current_orders = await page.query_selector_all('a.kok32b')
    #             current_count = len(current_orders)
                
    #             # Check if new orders loaded
    #             if current_count > last_count:
    #                 all_loaded_orders = current_orders
    #                 no_change_count = 0  # Reset no-change counter
    #                 self.fms_app.log_message(f"📊 {account['id']}: Loaded {current_count} orders...")
    #             else:
    #                 no_change_count += 1
    #                 # Try one more aggressive scroll if no change
    #                 if no_change_count == 1:
    #                     await page.evaluate('''() => {
    #                         window.scrollTo(0, document.body.scrollHeight + 500);
    #                     }''')
    #                     await asyncio.sleep(0.3)
                
    #             last_count = current_count
                
    #             # Early exit if we've loaded a lot and no change
    #             if current_count >= 50 and no_change_count >= 2:
    #                 break
            
    #         # Final check for any new content
    #         await page.evaluate('''() => {
    #             window.scrollTo(0, document.body.scrollHeight);
    #         }''')
    #         await asyncio.sleep(0.3)
            
    #         # Get final orders
    #         final_orders = await page.query_selector_all('a.kok32b')
    #         final_count = len(final_orders)
            
    #         if final_count > len(all_loaded_orders):
    #             all_loaded_orders = final_orders
    #             self.fms_app.log_message(f"📊 {account['id']}: Final load: {final_count} orders")
            
    #         # Filter by date if specified
    #         if target_formatted and all_loaded_orders:
    #             filtered_orders = []
    #             filtered_dates = []
    #             date_elements = await page.query_selector_all('span.sNKed5')
                
    #             for i, date_element in enumerate(date_elements):
    #                 if i >= len(all_loaded_orders):
    #                     break
                        
    #                 try:
    #                     text = await date_element.text_content()
    #                     text = text.strip()
                        
    #                     # Check if date matches target AND has "Delivered"
    #                     if target_formatted in text and "Delivered" in text:
    #                         print(text, date_element)
    #                         filtered_orders.append(all_loaded_orders[i])
    #                         filtered_dates.append(date_element)
                            
    #                 except Exception as e:
    #                     continue
                
    #             if filtered_orders:
    #                 self.fms_app.log_message(f"✅ {account['id']}: Found {len(filtered_orders)} orders from {target_formatted}")
    #                 return filtered_orders, filtered_dates
    #             else:
    #                 self.fms_app.log_message(f"⚠️ {account['id']}: No orders found for {target_formatted}")
    #                 return [], []
            
    #         # Return all orders if no date filter
    #         self.fms_app.log_message(f"✅ {account['id']}: Loaded {len(all_loaded_orders)} total orders")
    #         return all_loaded_orders, []
            
    #     except Exception as error:
    #         self.fms_app.log_message(f"❌ {account['id']}: Scroll error: {str(error)}")
    #         return [], []
    # #     #No orders found


    from datetime import datetime, timedelta
    import re

    async def scroll_to_load_all_orders(self, page, account, from_date):
        """Optimized scroll method to load all orders with 7-day delivery window"""
        try:
            all_loaded_orders = []
            last_count = 0
            max_scroll_attempts = 8
            scroll_attempt = 0
            no_change_count = 0
            
            # Parse target date and calculate 7-day window
            target_date = None
            window_end_date = None
            
            if from_date:
                from datetime import datetime, timedelta
                target_date = datetime.strptime(from_date, '%Y-%m-%d')
                # Calculate date 7 days after target (inclusive window)
                from datetime import datetime, timedelta
                window_end_date = target_date + timedelta(days=7)
                #self.fms_app.log_message(f"🎯 Filter window: {target_date.strftime('%Y-%m-%d')} to {window_end_date.strftime('%Y-%m-%d')}")
            
            # Initial wait for page to stabilize
            await asyncio.sleep(0.5)
            
            while scroll_attempt < max_scroll_attempts and no_change_count < 3:
                scroll_attempt += 1
                
                # Scroll to bottom
                await page.evaluate('''() => {
                    window.scrollTo({
                        top: document.body.scrollHeight,
                        behavior: 'smooth'
                    });
                }''')
                
                # Optimized wait
                if scroll_attempt <= 3:
                    await asyncio.sleep(0.8)
                else:
                    await asyncio.sleep(0.4)
                
                # Get current orders
                current_orders = await page.query_selector_all('a.kok32b')
                current_count = len(current_orders)
                
                # Check if new orders loaded
                if current_count > last_count:
                    all_loaded_orders = current_orders
                    no_change_count = 0
                    #self.fms_app.log_message(f"📊 {account['id']}: Loaded {current_count} orders...")
                else:
                    no_change_count += 1
                    if no_change_count == 1:
                        await page.evaluate('''() => {
                            window.scrollTo(0, document.body.scrollHeight + 500);
                        }''')
                        await asyncio.sleep(0.3)
                
                last_count = current_count
                
                # Early exit if we've loaded a lot and no change
                if current_count >= 50 and no_change_count >= 2:
                    break
            
            # Final check for any new content
            await page.evaluate('''() => {
                window.scrollTo(0, document.body.scrollHeight);
            }''')
            await asyncio.sleep(0.3)
            
            # Get final orders
            final_orders = await page.query_selector_all('a.kok32b')
            final_count = len(final_orders)
            
            if final_count > len(all_loaded_orders):
                all_loaded_orders = final_orders
                #self.fms_app.log_message(f"📊 {account['id']}: Final load: {final_count} orders")
            
            # ---- UPDATED: FILTER WITH 7-DAY WINDOW LOGIC ----
            if from_date and target_date and all_loaded_orders:
                filtered_orders = []
                filtered_dates = []
                date_elements = await page.query_selector_all('span.sNKed5')
                
                for i, date_element in enumerate(date_elements):
                    if i >= len(all_loaded_orders):
                        break
                    
                    try:
                        text = await date_element.text_content()
                        text = text.strip()
                        
                        # Check if text contains "Delivered"
                        if "Delivered" in text:
                            # Parse the delivery date from text
                            delivery_date = self.parse_delivery_date_from_text(text, target_date)
                            
                            if delivery_date:
                                if delivery_date < target_date:
                                    break
                                # Check if delivery date is within the 7-day window
                                # (target_date <= delivery_date <= window_end_date)
                                if target_date <= delivery_date <= window_end_date:
                                    days_difference = (delivery_date - target_date).days

                                    filtered_orders.append(all_loaded_orders[i])
                                    filtered_dates.append(date_element)
                                else:
                                    days_difference = (delivery_date - target_date).days
                                    print(f"⏩ SKIP (outside window: {days_difference} days): {text}")
                            else:
                                print(f"⚠️ Could not parse date: {text}")
                        
                    except Exception as e:
                        print(f"❌ Error processing order {i}: {e}")
                        continue
                
                if filtered_orders:
                    #self.fms_app.log_message(f"✅ {account['id']}: Found {len(filtered_orders)} orders delivered within 7-day window after {from_date}")
                    return filtered_orders, filtered_dates
                else:
                    self.fms_app.log_message(f"⚠️ {account['id']}: No orders delivered within 7-day window after {from_date}")
                    return [], []
            
            # Return all orders if no date filter
            self.fms_app.log_message(f"✅ {account['id']}: Loaded {len(all_loaded_orders)} total orders")
            return all_loaded_orders, []
            
        except Exception as error:
            import traceback
            traceback.print_exc()
            self.fms_app.log_message(f"❌ {account['id']}: Scroll error: {str(error)}")
            return [], []

    # Helper function for date parsing
    def parse_delivery_date_from_text(self, text, target_date):
        """Parse delivery date from text with smart year handling"""
        try:
            # Find date patterns like "Delivered on Jan 03" or "Dec 20, 2025"
            patterns = [
                r'Delivered on (\w{3} \d{1,2})(?:, (\d{4}))?',
                r'(\w{3} \d{1,2})(?:, (\d{4}))?',
            ]
            import re
            match = None
            for pattern in patterns:
                match = re.search(pattern, text)
                if match:
                    break
            
            if not match:
                return None
            
            # Extract components
            month_day = match.group(1)  # "Jan 03" or "Dec 20"
            year_str = match.group(2) if len(match.groups()) >= 2 else None
            
            # Determine year if not specified
            if year_str:
                year = int(year_str)
            else:
                # Smart year logic
                current_year = datetime.now().year
                month_name = month_day.split()[0]  # "Jan", "Dec", etc.
                month_num = datetime.strptime(month_name, '%b').month
                
                # If delivery month is before target month, assume next year
                if month_num < target_date.month:
                    year = current_year + 1
                else:
                    year = current_year
            
            # Create and parse full date
            full_date_str = f"{month_day} {year}"
            return datetime.strptime(full_date_str, '%b %d %Y')
            
        except Exception as e:
            print(f"Date parsing error: {e}")
            return None