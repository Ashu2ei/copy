# logistics_handler.py
import asyncio
import time
import os
import re
import pandas as pd
from datetime import datetime
import traceback

class LogisticsHandler:
    def __init__(self, fms_app):
        self.fms_app = fms_app

    def normalize_date_string(self, date_str):
        """Normalize date strings like 'Jan 02' or 'Jan 2' to 'Jan 2'"""
        # Remove leading zeros from day number
        return re.sub(r'(\b0)(\d+)', r'\2', date_str)  # 'Jan 02' → 'Jan 2'

    async def check_and_click_by_date(self, page, from_date):
        """Check if Order Confirmed date matches input date, then click"""
        try:
            #breakpoint()
            # Parse input date format: '2025-12-31' → 'Dec 31'
            target_date_obj = datetime.strptime(from_date, '%Y-%m-%d')
            target_month = target_date_obj.strftime('%b')  # Dec
            target_day = str(target_date_obj.day)  # 31
            target_formatted = f"{target_month} {target_day}"  # Dec 31
            
            # Find the date element with "Order Confirmed" text
            date_element = await page.query_selector('div.JPYbIS span')
            
            if not date_element:
                self.fms_app.log_message("❌ No date element found")
                return False
            
            # Get the full text content
            full_text = await date_element.text_content()
            full_text = full_text.strip()  # "Order Confirmed, Nov 05"
            
            # Check if "Order Confirmed" is present and date matches
            if "Order Confirmed" in full_text:
                # Extract the date part (e.g., "Nov 05")
                date_parts = full_text.split(',')
                if len(date_parts) > 1:
                    page_date_str = date_parts[1].strip()  # "Nov 05"
                    
                    # Compare with target date
                    if self.normalize_date_string(page_date_str) == target_formatted:
                        self.fms_app.log_message(f"✅ Date matches: {page_date_str}")
                        
                        # Click the element (or parent/link)
                        # await date_element.click()
                        # await asyncio.sleep(0.5)
                        return True
                    else:
                        self.fms_app.log_message(f"⚠️ Date mismatch: {page_date_str} ≠ {target_formatted}")
                        return False
                else:
                    self.fms_app.log_message(f"⚠️ Could not extract date from: {full_text}")
                    return False
            else:
                self.fms_app.log_message(f"⚠️ 'Order Confirmed' not found: {full_text}")
                return False
                
        except Exception as e:
            self.fms_app.log_message(f"❌ Date check error: {str(e)}")
            return False

    async def extract_otp_and_phone_from_page(self, page, order_num):
        """
        Extract OTP and Indian phone number from Flipkart page.

        Expected UI:
            OTP | 362683
            Phone: +91XXXXXXXXXX or XXXXXXXXXX
        """
        try:
            import re

            otp_value = None
            phone_value = None

            # =====================================================
            # 1️⃣ OTP EXTRACTION (FAST & ANCHORED)
            # =====================================================
            #breakpoint()
            otp_xpath = "//div[normalize-space()='OTP']/following-sibling::div"

            try:
                element = await page.wait_for_selector(
                    f"xpath={otp_xpath}",
                    timeout=5000
                )
                text = (await element.text_content()).strip()

                if text.isdigit() and len(text) in (4, 6):
                    otp_value = text
            except:
                pass

            # 🔁 OTP fallback (layout-safe)
            if not otp_value:
                fallback_xpath = (
                    "//div[.//text()[normalize-space()='OTP']]"
                    "//div[normalize-space() and string-length(text())>=4]"
                )
                elements = await page.query_selector_all(f"xpath={fallback_xpath}")

                for el in elements:
                    text = (await el.text_content()).strip()
                    if text.isdigit() and len(text) in (4, 6):
                        otp_value = text
                        break

            # =====================================================
            # 2️⃣ PHONE NUMBER EXTRACTION (INDIAN)
            # =====================================================
            phone_pattern = re.compile(r'^(?:\+91)?[6-9]\d{9}$')

            phone_elements = await page.query_selector_all("div.ohpx8d span")

            for el in phone_elements:
                text = (await el.text_content()).strip()
                text = text.replace(" ", "").replace("-", "")

                if phone_pattern.match(text):
                    phone_value = text
                    break

            # =====================================================
            # 3️⃣ LOGGING
            # =====================================================
            if otp_value:
                self.fms_app.log_message(
                    f"🔐 Order {order_num}: OTP found → {otp_value}"
                )
            else:
                self.fms_app.log_message(
                    f"⚠️ Order {order_num}: OTP not found"
                )

            if phone_value:
                self.fms_app.log_message(
                    f"📞 Order {order_num}: Phone found → {phone_value}"
                )
            else:
                self.fms_app.log_message(
                    f"⚠️ Order {order_num}: Phone number not found"
                )

            # =====================================================
            # 4️⃣ RETURN BOTH
            # =====================================================
            return {
                "otp": otp_value,
                "phone": phone_value
            }

        except Exception as e:
            self.fms_app.log_message(
                f"❌ Order {order_num}: OTP/Phone extraction error → {str(e)}"
            )
            return {
                "otp": None,
                "phone": None
            }
    
    def save_logistics_to_excel(self, account_id, order_id, from_date, logistics_data, excel_path=None):
        """Save logistics data to Excel file"""
        try:
            # Set default Excel path if not provided
            if excel_path is None:
                excel_path = r"C:\Users\Ashutosh Mishra\Desktop\projects\rps\flipkart_automation\order_logistics.xlsx"
            
            # Prepare data for this order
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            order_info = {
                'Account_ID': account_id,
                'Order_ID': order_id,
                'Delivery_Date': from_date,
                'Logistics_Info': logistics_data,
                'Timestamp': timestamp,
                'Status': 'Downloaded'
            }
            
            # Check if Excel file exists
            if os.path.exists(excel_path):
                try:
                    # Load existing data
                    df_existing = pd.read_excel(excel_path)
                    
                    # Check if this order already exists
                    if 'Order_ID' in df_existing.columns:
                        existing_order = df_existing[df_existing['Order_ID'] == order_id]
                        if not existing_order.empty:
                            # Update existing record
                            df_existing.loc[df_existing['Order_ID'] == order_id, 
                                          ['Logistics_Info', 'Timestamp', 'Status']] = [
                                              logistics_data, timestamp, 'Updated'
                                          ]
                            df_updated = df_existing
                        else:
                            # Add new row
                            df_new = pd.DataFrame([order_info])
                            df_updated = pd.concat([df_existing, df_new], ignore_index=True)
                    else:
                        df_new = pd.DataFrame([order_info])
                        df_updated = pd.concat([df_existing, df_new], ignore_index=True)
                        
                except Exception as e:
                    # If error reading, create new file
                    self.fms_app.log_message(f"⚠️ Error reading Excel, creating new: {e}")
                    df_updated = pd.DataFrame([order_info])
            else:
                # Create new Excel file
                df_updated = pd.DataFrame([order_info])
            
            # Save to Excel
            df_updated.to_excel(excel_path, index=False)
            
            self.fms_app.log_message(f"📊 Saved logistics data for order {order_id}")
            return True
            
        except Exception as e:
            traceback.print_exc()
            self.fms_app.log_message(f"❌ Error saving to Excel: {e}")
            return False
    
    async def extract_logistics_info(self, page, order_info):
        """Extract logistics information from the popup"""
        try:
            logistics_info = None
            
            # Wait a moment for popup to fully load
            await asyncio.sleep(1)
            
            # Method 1: Look for specific logistics text patterns
            logistics_patterns = [
                r'Ekart Logistics - [A-Z0-9]+',  # Ekart Logistics - FMPP2453675856
                r'Shadowfax - [A-Z0-9]+',
                r'Tracking ID: [A-Z0-9]+',
                r'AWB No: [A-Z0-9]+',
                r'FMPP\d+',  # FMPP followed by numbers
            ]
            
            # Get all text content from the popup
            try:
                # Try to find the popup container first
                popup_selectors = [
                    'div[role="dialog"]',
                    'div.modal-content',
                    'div.popup',
                    'div[class*="modal"]',
                    'div[class*="popup"]',
                    'div[class*="dialog"]'
                ]
                
                popup_element = None
                for selector in popup_selectors:
                    try:
                        popup_element = await page.query_selector(selector)
                        if popup_element:
                            break
                    except:
                        continue
                
                # If we found a popup, get its text
                if popup_element:
                    popup_text = await popup_element.text_content()
                    popup_text = popup_text.strip()
                    
                    # Search for logistics patterns
                    for pattern in logistics_patterns:
                        match = re.search(pattern, popup_text)
                        if match:
                            logistics_info = match.group(0)
                            self.fms_app.log_message(f"✅ Found logistics: {logistics_info}")
                            return logistics_info
                
                # Method 2: Look for specific divs
                all_divs = await page.query_selector_all('div')
                for div in all_divs:
                    try:
                        text = await div.text_content()
                        text = text.strip()
                        
                        if any(keyword in text for keyword in ['Ekart Logistics', 'FMPP', 'Tracking', 'AWB']):
                            # Extract just the tracking number
                            if ' - ' in text:
                                logistics_info = text.split(' - ')[-1].strip()
                            else:
                                logistics_info = text
                            
                            self.fms_app.log_message(f"✅ Extracted logistics: {logistics_info}")
                            return logistics_info
                    except:
                        continue
            
            except Exception as e:
                self.fms_app.log_message(f"⚠️ Error extracting logistics: {e}")
            
            return logistics_info
            
        except Exception as e:
            self.fms_app.log_message(f"❌ Error in extract_logistics_info: {e}")
            return None
    
    async def handle_logistics_popup(self, page, account, order_info, from_date):
        """Handle the logistics popup after clicking green circle - extract and save to Excel"""
        try:
            # 1. Wait for popup to appear
            await asyncio.sleep(1)
            
            # 2. Extract logistics information
            logistics_info = None
            
            # Try multiple ways to find logistics data
            selectors_to_try = [
                'div:has-text("Ekart Logistics")',
                'div:has-text("Tracking")',
                '//div[contains(text(), "FMPP")]',
                '//div[contains(text(), "Logistics")]',
                'span:has-text("Ekart")',
            ]
            
            for selector in selectors_to_try:
                try:
                    if selector.startswith('//'):
                        element = await page.query_selector(f"xpath={selector}")
                    else:
                        element = await page.query_selector(selector)
                    
                    if element:
                        text = await element.text_content()
                        text = text.strip()
                        
                        # Extract the tracking number
                        if ' - ' in text:
                            # Format: "Ekart Logistics - FMPP2453675856"
                            logistics_info = text.split(' - ')[-1].strip()
                        elif ':' in text:
                            # Format: "Tracking ID: FMPP2453675856"
                            logistics_info = text.split(':')[-1].strip()
                        else:
                            logistics_info = text
                        
                        self.fms_app.log_message(f"✅ Found logistics: {logistics_info}")
                        break
                except:
                    continue
            
            # 3. Save to Excel if found
            if logistics_info:
                success = self.save_logistics_to_excel(
                    account_id=account['id'],
                    order_id=order_info['order_id'],
                    from_date=from_date,
                    logistics_data=logistics_info
                )
                
                if success:
                    self.fms_app.log_message(f"📊 Saved to Excel: {logistics_info}")
                else:
                    self.fms_app.log_message("⚠️ Could not save to Excel")
            else:
                self.fms_app.log_message("⚠️ No logistics data found")
                logistics_info = "Not found"
            
            # 4. Close the popup
            try:
                close_buttons = [
                    'button[aria-label="Close"]',
                    'button:has-text("Close")',
                    'svg[aria-label="Close"]',
                    'div[role="button"][aria-label="Close"]'
                ]
                
                for btn in close_buttons:
                    try:
                        close_btn = await page.query_selector(btn)
                        if close_btn:
                            await close_btn.click()
                            await asyncio.sleep(0.5)
                            self.fms_app.log_message("✅ Closed popup")
                            break
                    except:
                        continue
            except:
                pass  # Ignore if can't close
            
            return logistics_info
            
        except Exception as e:
            self.fms_app.log_message(f"❌ Error handling logistics popup: {e}")
            return None
    
    def extract_shadowfax_code(self, logistics_text):
        """Extract Shadowfax tracking code and return formatted text"""
        try:
            # Shadowfax-specific patterns
            patterns = [
                r'Shadowfax\s*[-:]\s*([A-Z0-9]+)',  # Shadowfax - SF123...
                r'\bSF\d+[A-Z]?\b',                 # SF1673072128F
                r'\bSF\s*\d+[A-Z]?\b',              # SF 1673072128F
            ]

            for pattern in patterns:
                match = re.search(pattern, logistics_text, re.IGNORECASE)
                if match:
                    # If pattern has a capture group, use it
                    if match.lastindex:
                        code = match.group(1)
                    else:
                        code = match.group(0)

                    # Final cleanup
                    code = code.replace(" ", "").strip(".,:;- ")

                    # Ensure it actually looks like a code
                    if not code.upper().startswith("SF"):
                        continue

                    result = f"Shadowfax - {code}"
                    self.fms_app.log_message(f"📦 Shadowfax code found: {result}")
                    return result

            # Fallback: scan words
            for word in logistics_text.split():
                word = word.strip(".,:;- ")
                if word.upper().startswith("SF") and any(char.isdigit() for char in word):
                    result = f"Shadowfax - {word}"
                    self.fms_app.log_message(f"📦 Found SF in text: {result}")
                    return result

            return None

        except Exception as e:
            self.fms_app.log_message(f"⚠️ Error extracting Shadowfax: {e}")
            return None
    
    async def extract_and_save_ekart(self, page, account, order_info, location,from_date = None, otp_phone = None):
        """Extract Ekart / Shadowfax data and save to Excel"""
        try:
            # Click green circle
            await page.click('circle[fill="#008C00"]')
            #self.fms_app.log_message("✅ Processing Fms and Shadowfax Data")
            await asyncio.sleep(1)

            # Get page text
            all_text = await page.evaluate("document.body.innerText")

            ekart_line = None
            shadow_fax_line = None

            # Search lines
            for line in all_text.split('\n'):
                line = line.strip()
                if "Ekart" in line:
                    ekart_line = line
                    break
                if "Shadowfax" in line:
                    shadow_fax_line = line
                    break

            # ❌ If neither found
            if not ekart_line and not shadow_fax_line:
                self.fms_app.log_message("❌ No Ekart or Shadowfax line found")
                await page.keyboard.press('Escape')
                return False

            # ✅ Extract tracking code
            if ekart_line:
                self.fms_app.log_message(f"✅ Found Ekart: {ekart_line}")
                tracking_code = self.extract_fmp_code(ekart_line)
            else:
                self.fms_app.log_message(f"✅ Found Shadowfax: {shadow_fax_line}")
                tracking_code = self.extract_shadowfax_code(shadow_fax_line)

            if not tracking_code:
                tracking_code = "UNKNOWN"
            
            # Save to Excel
            if otp_phone:
                success = self.save_to_excel(
                    account_id=account['id'],
                    order_id=order_info['order_id'],
                    order_date=from_date,
                    logistic_text=tracking_code,
                    location = location,
                    otp_phone = otp_phone
                )
            else:
                success = self.save_to_excel(
                    account_id=account['id'],
                    order_id=order_info['order_id'],
                    order_date=from_date,
                    logistic_text=tracking_code,
                    location = location,
                    #supercoin_balance=supercoin_balance
                )

            # Close popup
            await page.keyboard.press('Escape')
            await asyncio.sleep(0.5)

            return success

        except Exception as e:
            self.fms_app.log_message(f"❌ Error: {e}")
            return False
    
    def extract_fmp_code(self, ekart_text):
        """Extract FMP code from Ekart text"""
        try:
            patterns = [
                # FMP codes (Ekart Logistics)
                r'FMP[A-Z]\d+',            # FMPC5566434649, FMPP2453675856
                r'FMP\d+',                 # FMP5566434649 (if no letter)
                r'FMP[A-Z]?\s*\d+',        # FMP C5566434649 (with space)
                
                # SF codes (Shadowfax)
                r'SF\d+[A-Z]?',            # SF1673072128F, SF1673072128
                r'SF\d+\w*',               # SF1673072128F, SF1673072128A
                
                # Generic patterns (catch all)
                r'-\s*([A-Z0-9]+[A-Z]?)$',     # Get text after dash (ends with optional letter)
                r'-\s*(\w+\d+\w*)$',           # Get alphanumeric after dash
                r'([A-Z]{2,}\d+[A-Z]?)',       # Any 2+ letters followed by numbers and optional letter
                r'([A-Z]+\d+\w*)',             # Letters, numbers, optional characters
            ]
            
            for pattern in patterns:
                match = re.search(pattern, ekart_text)
                if match:
                    return match.group(0).strip()
            
            # If no pattern matches, try to extract after dash
            if ' - ' in ekart_text:
                parts = ekart_text.split(' - ')
                if len(parts) > 1:
                    return parts[1].strip()
            
            return None
            
        except Exception as e:
            self.fms_app.log_message(f"⚠️ Error extracting FMP: {e}")
            return None
    
    def extract_tracking_code(self, logistic_text):
        """
        Prefer Ekart (FMP*) code.
        Else fallback to Shadowfax (SF*) code.
        """
        if not logistic_text:
            return None

        # 1️⃣ Try Ekart / FMP first
        fmp_match = re.search(r'\bFMP[A-Z0-9]+\b', logistic_text, re.IGNORECASE)
        if fmp_match:
            return fmp_match.group(0)

        # 2️⃣ Try Shadowfax / SF
        sf_match = re.search(r'\bSF\d+[A-Z]?\b', logistic_text, re.IGNORECASE)
        if sf_match:
            return sf_match.group(0)

        return None
    
    # def save_to_excel(self, account_id, order_id, order_date, logistic_text,location,excel_path=None, otp_phone = None):
    #     """Save all data to Excel"""
    #     try:
    #         if not otp_phone:
    #             if excel_path is None:
    #                 excel_path = r"C:\Users\Ashutosh Mishra\Desktop\projects\rps\flipkart_automation\ekart_data.xlsx"
                
    #             # Prepare data
    #             timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
    #             data = {
    #                 'Account_ID': account_id,
    #                 'Order_ID': order_id,
    #                 'Order_Date': order_date,
    #                 'Tracking_Full_Text': logistic_text,
    #                 'tracking_code': self.extract_tracking_code(logistic_text),
    #                 'Extraction_Time': timestamp,
    #                 'Status': 'Extracted',
    #                 #'SuperCoin Balance' :supercoin_balance
    #             }
                
    #             # Create DataFrame
    #             df_new = pd.DataFrame([data])
                
    #             # Check if file exists
    #             if os.path.exists(excel_path):
    #                 # Load existing and append
    #                 df_existing = pd.read_excel(excel_path)
    #                 df_combined = pd.concat([df_existing, df_new], ignore_index=True)
    #             else:
    #                 df_combined = df_new
                
    #             # Save to Excel
    #             df_combined.to_excel(excel_path, index=False)
                
    #             self.fms_app.log_message(f"📊 Saved to Excel: Account={account_id}")
    #             return True
    #         else:
                
    #             otp_phone_path = r"C:\Users\Ashutosh Mishra\Desktop\projects\rps\flipkart_automation\otp_phone_ekart_data.xlsx"
                
    #             # Prepare data
    #             timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    #             #breakpoint()
    #             data = {
    #                 'Account_ID': account_id,
    #                 'Order_ID': order_id,
    #                 'Tracking_Full_Text': logistic_text,
    #                 #'tracking_code': self.extract_tracking_code(logistic_text),
    #                 #'Extraction_Time': timestamp,
    #                 'Otp' : otp_phone['otp'],
    #                 'Phone No': otp_phone['phone'],
    #                 #'Status': 'Extracted',
    #                 #'SuperCoin Balance' :supercoin_balance
    #             }
                
    #             # Create DataFrame
    #             df_new = pd.DataFrame([data])
                
    #             # Check if file exists
    #             if os.path.exists(otp_phone_path):
    #                 # Load existing and append
    #                 df_existing = pd.read_excel(otp_phone_path)
    #                 df_combined = pd.concat([df_existing, df_new], ignore_index=True)
    #             else:
    #                 df_combined = df_new
                
    #             # Save to Excel
    #             df_combined.to_excel(otp_phone_path, index=False)
                
    #             self.fms_app.log_message(f"📊 Saved to Excel: Account={account_id}")
    #             return True

            
    #     except Exception as e:
    #         self.fms_app.log_message(f"❌ Excel error: {e}")
    #         return False
    def save_to_excel(
        self,
        account_id,
        order_id,
        order_date,
        logistic_text,
        location,
        excel_path=None,
        otp_phone=None
    ):
        """Save all data to Excel at selected location"""
        try:
            # ✅ Ensure base folder exists
            os.makedirs(location, exist_ok=True)

            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # =====================================================
            # CASE 1️⃣ : NORMAL EKART DATA
            # =====================================================
            if not otp_phone:
                # ✅ Build path dynamically
                excel_path = os.path.join(location, "ekart_data.xlsx")

                data = {
                    'Account_ID': account_id,
                    'Order_ID': order_id,
                    #'Order_Date': order_date,
                    'Tracking_Full_Text': logistic_text,
                    #'tracking_code': self.extract_tracking_code(logistic_text),
                    #'Extraction_Time': timestamp,
                    #'Status': 'Extracted'
                }

                df_new = pd.DataFrame([data])

                if os.path.exists(excel_path):
                    df_existing = pd.read_excel(excel_path)
                    df_combined = pd.concat([df_existing, df_new], ignore_index=True)
                else:
                    df_combined = df_new

                df_combined.to_excel(excel_path, index=False)

                self.fms_app.log_message(
                    f"📊 Saved Ekart data → {excel_path}"
                )
                return True

            # =====================================================
            # CASE 2️⃣ : OTP + PHONE DATA
            # =====================================================
            else:
                otp_phone_path = os.path.join(location, "otp_phone_ekart_data.xlsx")

                data = {
                    'Account_ID': account_id,
                    'Order_ID': order_id,
                    'Tracking_Full_Text': logistic_text,
                    'Otp': otp_phone.get('otp'),
                    'Phone No': otp_phone.get('phone'),
                    #'Extraction_Time': timestamp
                }

                df_new = pd.DataFrame([data])

                if os.path.exists(otp_phone_path):
                    df_existing = pd.read_excel(otp_phone_path)
                    df_combined = pd.concat([df_existing, df_new], ignore_index=True)
                else:
                    df_combined = df_new

                df_combined.to_excel(otp_phone_path, index=False)

                self.fms_app.log_message(
                    f"📊 Saved OTP data → {otp_phone_path}"
                )
                return True

        except Exception as e:
            self.fms_app.log_message(f"❌ Excel error: {e}")
            return False

        

    def save_supercoins_into_excel(self, account_id, location, supercoins, excel_path=None):
        """Save supercoins to Excel - APPENDS to existing file"""
        try:
            # Validate location
            if not location:
                raise ValueError("Download location is empty")

            # Keep Excel file name SAME
            file_name = "supercoins.xlsx"

            # Build correct excel path
            excel_path = os.path.join(location, file_name)

            # Ensure directory exists
            os.makedirs(location, exist_ok=True)

            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            data = {
                'Account_ID': account_id,
                'Supercoins': supercoins,
                'Extracted_Time': timestamp
            }

            df_new = pd.DataFrame([data])

            # Append or create
            if os.path.exists(excel_path):
                df_existing = pd.read_excel(excel_path)

                # Remove duplicate account entry
                if 'Account_ID' in df_existing.columns:
                    df_existing = df_existing[df_existing['Account_ID'] != account_id]

                df_combined = pd.concat([df_existing, df_new], ignore_index=True)
            else:
                df_combined = df_new

            # Save
            df_combined.to_excel(excel_path, index=False)

            # self.fms_app.log_message(
            #     f"💰 Supercoins saved: {account_id} = {supercoins}"
            # )
            self.fms_app.log_message(
                f"📁 File saved at: {excel_path}"
            )

            return True

        except Exception as e:
            self.fms_app.log_message(f"❌ Supercoins Excel error: {e}")
            return False
