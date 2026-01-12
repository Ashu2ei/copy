import asyncio
import random
import pandas as pd
import os
import time
from datetime import datetime
from playwright.async_api import async_playwright, TimeoutError
from concurrent.futures import ThreadPoolExecutor
# from .order_scraper import OrderScraper
from .invoice_downloader import LogisticsHandler
from.order_scraper import OrderScraper
class Runner:
    def __init__(self, fms_app):
        self.fms_app = fms_app
        self.processing = False
        self.worker_count = 5  # Concurrent browsers
        self.logistic_handler = LogisticsHandler(fms_app)
        self.order_scrapper = OrderScraper(fms_app)
        self.stop_processing = False
        self.download_location = ""
        print(self.download_location)
        
    async def process_batch(self, accounts, location, from_date = None, fetch_supercoins = None, otp = None):
        self.stop_processing = False
        """Process all accounts in batch - downloads 1 invoice per user"""
        #os.makedirs(download_path, exist_ok=True)
        
        self.fms_app.log_message(f"🚀 Starting batch processing for {len(accounts)} accounts")
        self.fms_app.log_message(f"⚡ Using {self.worker_count} concurrent workers")
        
        # Create a queue of accounts
        start_time = time.time()
        account_queue = list(accounts)
        processed = 0
        failed = 0
        skipped = 0
        
        # Process accounts with controlled concurrency
        async def process_with_semaphore(account):    
            nonlocal processed, failed, skipped
            if self.stop_processing:
                skipped += 1
                return
            try:
                result = await self.process_single_account(account,location ,from_date, fetch_supercoins, otp)
                if result == "success":
                    processed += 1
                elif result == "skipped":
                    skipped += 1
                else:
                    failed += 1
                
                # Update progress
                total_done = processed + failed + skipped
                progress = f"Progress: {total_done}/{len(accounts)} " \
                          f"({total_done/len(accounts)*100:.1f}%)"
                self.fms_app.status_var.set(progress)
                
                if total_done % 10 == 0 or total_done == len(accounts):
                    self.fms_app.log_message(
                        f"📊 {progress} | ✅ Success: {processed} | ⚠️ Skipped: {skipped} | ❌ Failed: {failed}"
                    )
                    
            except Exception as e:
                self.fms_app.log_message(f"❌ Worker error for {account['id']}: {str(e)}")
                failed += 1
        
        # Use semaphore to limit concurrency
        import asyncio
        semaphore = asyncio.Semaphore(self.worker_count)
        
        async def worker_wrapper(account):
            async with semaphore:
                # Check if we should stop before starting a new account
                if self.stop_processing:
                    return
                await process_with_semaphore(account)
        
        # Start all tasks
        tasks = [worker_wrapper(account) for account in account_queue]
        await asyncio.gather(*tasks, return_exceptions=True)
        
        # Final summary
        total = time.time() - start_time
        self.fms_app.log_message(f"✅ COMPLETED in {(total)}")
        self.fms_app.log_message(f"🏁 Batch complete!")
        self.fms_app.log_message(f"📈 Results: {processed} succeeded, {skipped} skipped, {failed} failed")
        return {"processed": processed, "skipped": skipped, "failed": failed}
       
    
    async def process_single_account(self, account ,location, from_date, fetch_supercoins = None, otp = None):
        """Process ONE account - download ALL invoices"""
        try:
            start_time = time.time()
            total_invoices_downloaded = 0
            failed_downloads = 0
            #breakpoint()
            async with async_playwright() as p:
                # Launch browser
                #browser = await p.chromium.launch(headless=False)
                browser = await p.chromium.launch(
                    headless=True,  # ⚡ No GUI = Much faster
                    #args=['--disable-gpu', '--disable-dev-shm-usage']
                    args=[
                        '--disable-gpu',
                        '--disable-dev-shm-usage',
                        '--no-sandbox',
                        '--disable-setuid-sandbox',
                        '--disable-extensions',
                        '--disable-software-rasterizer',
                        '--disable-background-networking',
                        '--disable-default-apps',
                        '--disable-sync',
                        '--disable-translate',
                        '--no-first-run',
                        '--disable-features=site-per-process,TranslateUI',
                    ]
                )
                
                DOWNLOAD_PATH = str(location)#r"C:\Users\Ashutosh Mishra\Desktop\projects\rps\flipkart_automation\invoice_downloads"
                context = await browser.new_context(
                    accept_downloads=True,
                )

                #commenting for testing
                # await context.route("**/*.{png,jpg,jpeg,gif,svg,ico}", lambda route: route.abort())
                # await context.route("**/*.css", lambda route: route.abort())
                # await context.route("**/*.woff2", lambda route: route.abort())
                # await context.route(
                #     lambda req: req.resource_type in ['image', 'stylesheet', 'font', 'media'],
                #     lambda route: route.abort()
                # )

                
                # Inject cookies
                if from_date:# and to_date:
                    self.fms_app.log_message(f"📅 Applying date filter: {from_date}")
                cookie_str = account.get('cookie', '')
                if cookie_str:
                    cookies_list = self.parse_cookie_string(account['id'], cookie_str)
                    if cookies_list:
                        await context.add_cookies(cookies_list)
                
                page = await context.new_page()

                if fetch_supercoins:
                    supercoin_balance = await self.order_scrapper.get_supercoin_balance(page, account)
                    success = self.logistic_handler.save_supercoins_into_excel(account['id'], location,supercoin_balance)
                    await page.close()
                    await browser.close()
                    return {"status": "supercoin_only", "balance": supercoin_balance} # this will return the data on the screen
                # Navigate and login
                #await page.goto("https://www.flipkart.com/account/login?ret=/", wait_until='domcontentloaded')

                await page.goto("https://www.flipkart.com/account/orders", wait_until='domcontentloaded')
                
                # Check if logged in
                current_url = page.url.lower()
                if "login" in current_url or "signin" in current_url:
                    self.fms_app.log_message(f"❌ {account['id']}: Login failed - skipping")
                    await browser.close()
                    return {"status": "failed", "downloaded": 0, "time_taken": 0}
                
                # Check if there are any orders
                try:
                    no_orders = await page.query_selector('text=/No orders|no order history|You have no orders/i')
                    if no_orders:
                        self.fms_app.log_message(f"⚠️ {account['id']}: No orders found - skipping")
                        await browser.close()
                        return {"status": "skipped", "downloaded": 0, "time_taken": 0}
                except:
                    pass
                
                # ========== SCROLL DOWN TO LOAD ALL ORDERS ==========
                #breakpoint()
                self.fms_app.log_message(f"📜 {account['id']}: Scrolling to load all orders...")
                if otp:
                    all_orders, matching_dates = await self.order_scrapper.scroll_to_load_all_otp(page, account)
                else:
                    all_orders, matching_dates  = await self.order_scrapper.scroll_to_load_all_orders(page, account, from_date)
                    # target_date_obj = datetime.strptime(from_date, '%Y-%m-%d')
                    # target_formatted = target_date_obj.strftime('%b %d')  # "Dec 31"
                    # output = []
                    # for i in all_orders:
                    #     order_text = await i.text_content()
                    #     order_text = order_text.strip()
                        
                    #     if target_formatted in order_text:
                    #         output.append(i)
                    #     else:
                    #         pass
                    # all_orders = output
                if not all_orders:
                    self.fms_app.log_message(f"⚠️ {account['id']}: No orders found - skipping")
                    await browser.close()
                    return {"status": "skipped", "downloaded": 0, "time_taken": 0}

                total_orders = len(all_orders)
                
                #self.fms_app.log_message(f"📊 {account['id']}: Total Arriving Today orders found: {total_orders}")
                order_urls = await self.order_scrapper.extract_order_urls(all_orders)

                
                self.fms_app.log_message(f"🔗 Extracted {len(order_urls)} order URLs")
                
                # ========== PROCESS EACH ORDER BY DIRECT URL ==========
                #self.fms_app.log_message(f"🚀 Starting to download ALL {total_orders} invoices...")
                processed_orders = set()  # Track which orders we've already processed
                for order_info in order_urls:
                    if self.fms_app.runner.stop_processing:
                        self.fms_app.log_message(f"🛑 Stopping mid-account for {account['id']}")
                        await browser.close() # Clean up
                        return "skipped"
                    order_num = order_info['index'] + 1
                    order_start_time = time.time()
                    
                    # Skip if we've already processed this order
                    if order_info['order_id'] in processed_orders:
                        self.fms_app.log_message(f"⏭️ Order {order_num}: Already processed, skipping")
                        continue
                    
                    try:
                        self.fms_app.log_message(f"📦 Processing order {order_num}/{total_orders} (ID: {order_info['order_id'][:20]}...)")
                        
                        # ========== METHOD 1: Direct navigation to order URL ==========
                        if order_info['full_url']:
                            try:
                                await page.goto(order_info['full_url'], wait_until='domcontentloaded')
                                await asyncio.sleep(1)
                            except:
                                # If direct URL fails, try clicking the element
                                self.fms_app.log_message(f"⚠️ Direct URL failed, trying to find and click order...")
                                # await page.goto("https://www.flipkart.com/account/orders", wait_until='networkidle')
                                #await asyncio.sleep(1)
                                
                                # ✅ Optimized:
                                await page.goto("https://www.flipkart.com/account/orders", wait_until='domcontentloaded')
                                await asyncio.sleep(1)  # Reduced from 2 seconds
                                                                
                                # Find and click this specific order
                                order_selector = f'a[href*="{order_info["order_id"]}"]'
                                try:
                                    await page.wait_for_selector(order_selector, timeout=5000)
                                    await page.click(order_selector)
                                    await page.wait_for_load_state("domcontentloaded")
                                    await asyncio.sleep(1)
                                except:
                                    self.fms_app.log_message(f"❌ Order {order_num}: Could not find order link")
                                    failed_downloads += 1
                                    continue
                        else:
                            # Go to orders page and click by index
                            await page.goto("https://www.flipkart.com/account/orders", wait_until='domcontentloaded')
                            await asyncio.sleep(1)
                            
                            # Get fresh list of orders
                            current_orders = await page.query_selector_all('a.kok32b')
                            if order_info['index'] < len(current_orders):
                                await current_orders[order_info['index']].click()
                                await page.wait_for_load_state("domcontentloaded")
                                await asyncio.sleep(1)
                            else:
                                self.fms_app.log_message(f"❌ Order {order_num}: Index out of range")
                                failed_downloads += 1
                                continue
                        
                        # ========== TRY TO DOWNLOAD INVOICE ========   ==
                        download_success = False
                        #breakpoint()
                        method = {"type": "xpath", "selector": "//div[normalize-space()='Download Invoice']", "timeout": 2000}
                                
                        try:
                            if method["type"] == "xpath":
                                await page.wait_for_selector(f"xpath={method['selector']}", timeout=method["timeout"])
                                # ✅ Optimized:
                                #await page.wait_for_selector(f"xpath={method['selector']}", timeout=2000)  # Reduced timeout
                                download_element = await page.query_selector(f"xpath={method['selector']}")
                                if (download_element and await download_element.is_visible()) and not otp:
                                    #breakpoint()
                                    if await self.logistic_handler.check_and_click_by_date(page, from_date):
                                    #async with page.expect_download(timeout=15000) as download_info:
                                    
                                        async with page.expect_download(timeout=5000) as download_info:
                                            await download_element.click()
                                        
                                        download = await download_info.value
                                        download_success = True
                                    #breakpoint()
                                    #success = await self.logistic_handler.check_and_click_by_date(page, from_date)
                                    try:
                                        success = await self.logistic_handler.extract_and_save_ekart(
                                            page=page,
                                            account=account,
                                            order_info=order_info,
                                            location = location,
                                            from_date=from_date,
                                            #supercoin_balance=supercoin_balance

                                        )

                                        if success:
                                            pass
                                            #self.fms_app.log_message("✅ Ekart data saved to Excel")
                                        else:
                                            self.fms_app.log_message("⚠️ Failed to save Ekart data")
                                    except:
                                        pass
                                elif otp:
                                    otp_phone = await self.logistic_handler.extract_otp_and_phone_from_page(page, order_num)
                                    success = await self.logistic_handler.extract_and_save_ekart(
                                        page = page,
                                        account = account,
                                        order_info = order_info,
                                        location = location,
                                        otp_phone = otp_phone
                                    )
                                    if success:
                                        self.fms_app.log_message(
                                            f"✅ Order {order_num}: OTP & phone extracted successfully"
                                        )
                                    else:
                                        self.fms_app.log_message(
                                            f"❌ Order {order_num}: OTP extraction failed"
                                        )
                                        failed_downloads += 1

                                    # 🔴 CRITICAL: skip invoice logic entirely
                                    continue
                                                                
                        except Exception as e:
                            continue  # Try next method
                        
                        # ========== SAVE DOWNLOADED FILE ==========
                        if download_success:
                            # Generate filename
                            account_clean = account['id'].split('@')[0]
                            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                            
                            if download.suggested_filename:
                                filename = f"{account_clean}_order{order_num}_{order_info['order_id'][-10:]}_{timestamp}_{download.suggested_filename}"
                            else:
                                filename = f"{account_clean}_order{order_num}_{order_info['order_id'][-10:]}_{timestamp}_invoice.pdf"
                            
                            await download.save_as(os.path.join(DOWNLOAD_PATH, filename))
                            total_invoices_downloaded += 1
                            processed_orders.add(order_info['order_id'])
                            
                            order_time = time.time() - order_start_time
                            self.fms_app.log_message(f"✅ Order {order_num}: Invoice saved as {filename} ({order_time:.1f}s)")
                            
                        else:
                            self.fms_app.log_message(f"❌ Order {order_num}: No download button found")
                            failed_downloads += 1
                        
                    except Exception as e:
                        self.fms_app.log_message(f"❌ Order {order_num}: Error: {str(e)}")
                        failed_downloads += 1
                
                # ========== FINAL STATISTICS ==========
                total_time = time.time() - start_time
                
                self.fms_app.log_message("=" * 60)
                self.fms_app.log_message(f"📊 DOWNLOAD COMPLETE - {account['id']}")
                self.fms_app.log_message(f"   Total orders: {total_orders}")
                self.fms_app.log_message(f"   Invoices downloaded: {total_invoices_downloaded}")
                self.fms_app.log_message(f"   Failed downloads: {failed_downloads}")
                self.fms_app.log_message(f"   Success rate: {(total_invoices_downloaded/total_orders*100):.1f}%")
                self.fms_app.log_message(f"   Total time: {total_time:.1f} seconds")
                self.fms_app.log_message(f"   Average time per order: {total_time/total_orders:.1f} seconds")
                self.fms_app.log_message("=" * 60)
                
                await browser.close()
                
                return {
                    "status": "success" if total_invoices_downloaded > 0 else "partial",
                    "downloaded": total_invoices_downloaded,
                    "failed": failed_downloads,
                    "total": total_orders,
                    "time_taken": total_time,
                    "average_time": total_time / total_orders
                }
                
        except Exception as e:
            self.fms_app.log_message(f"❌ {account['id']}: Fatal error: {str(e)}")
            return {"status": "failed", "downloaded": 0, "time_taken": 0}
    
    def parse_cookie_string(self, account_id, cookie_str):
        """Parse cookie string to Playwright format"""
        cookies = []
        try:
            pairs = cookie_str.split('; ')
            for pair in pairs:
                if '=' in pair:
                    name, value = pair.split('=', 1)
                    cookie_dict = {
                        'name': name.strip(),
                        'value': value.strip(),
                        'domain': '.flipkart.com',
                        'path': '/'
                    }
                    cookies.append(cookie_dict)
            return cookies
        except Exception as e:
            self.fms_app.log_message(f"ERROR parsing cookie for {account_id}: {str(e)}")
            return []