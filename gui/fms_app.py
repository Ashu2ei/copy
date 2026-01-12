


##################################
import tkinter as tk
from tkinter import filedialog
import threading
import asyncio
import json
import os
import time
from tkinter import *
from tkinter import filedialog, messagebox, ttk
from tkinter import Spinbox
import ttkbootstrap as tb

# Import from automation module
from automation.runner import Runner
from .id_processor import IDProcessor

class FMSApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Flipkart Management System Pro")
        self.root.geometry("1400x800")
        
        # Cookie data storage
        self.cookie_data = []
        self.current_account = None
        self.runner = Runner(self)  # Create runner instance
        
        # Batch processing variables
        self.is_batch_running = False
        self.batch_thread = None

        ###################

       
        ################
        
        # ---------------- Sidebar ----------------
        # Save sidebar as instance variable
        self.sidebar = Frame(root, bg="#0f2d3a", width=280)
        self.sidebar.pack(side=LEFT, fill=Y, padx=5, pady=5)
        
        # Label(self.sidebar, text="FMS Pro", bg="#0f2d3a", fg="white",
        #       font=("Arial", 24, "bold")).pack(pady=20)
        
        # Account selection dropdown
        Label(self.sidebar, text="Select Account:", bg="#0f2d3a", fg="white").pack(pady=5)
        
        self.account_var = StringVar()
        self.account_combo = ttk.Combobox(self.sidebar, textvariable=self.account_var, 
                                          state="readonly", width=25)
        self.account_combo.pack(pady=10)
        self.account_combo.bind("<<ComboboxSelected>>", self.on_account_select)
        
        # Load cookies button
        tb.Button(self.sidebar, text="Load Cookies JSON", 
                  command=self.load_cookies_file, bootstyle="info").pack(pady=10)
        
        # Cookie file path display
        self.cookie_path_var = StringVar(value="No cookies loaded")
        Label(self.sidebar, textvariable=self.cookie_path_var, bg="#0f2d3a", fg="#90CAF9", 
              wraplength=250).pack(pady=10, padx=5)
        
        # Account info display
        self.account_info = Label(self.sidebar, text="", bg="#0f2d3a", fg="white", 
                                  wraplength=250, justify=LEFT)
        self.account_info.pack(pady=10, padx=5)
        
        # Add batch controls to sidebar
        self.add_batch_controls()
        
        # ADD THIS: Initialize ID Processor
        self.id_processor = IDProcessor(self.sidebar, self)

        # ---------------- Main Area ----------------
        main_frame = Frame(root, bg="#e8f4f8")
        main_frame.pack(side=RIGHT, fill=BOTH, expand=True)
        
        # Control buttons
        btn_frame = Frame(main_frame, bg="#e8f4f8")
        btn_frame.pack(pady=10)

        tb.Button(
            btn_frame,
            text="Test Login",
            bootstyle="warning",
            command=self.test_login,
            width=15
        ).grid(row=0, column=3, padx=10, pady=5)

        # tb.Button(
        #     btn_frame,
        #     text="Register User",
        #     bootstyle="info",
        #     command=self.register_user,
        #     width=15
        # ).grid(row=0, column=4, padx=10, pady=5)

        tb.Button(
            btn_frame,
            text="Start Single with ID",
            bootstyle="primary",
            command=self.start_single_with_id,
            width=17
        ).grid(row=0, column=5, padx=10, pady=5)


        
        
        # Progress display frame
        progress_frame = Frame(main_frame, bg="#e8f4f8")
        progress_frame.pack(pady=10, fill=X, padx=20)
        
        # Progress labels
        self.progress_stats = Label(progress_frame, text="Ready", bg="#e8f4f8", 
                                    font=("Arial", 10))
        self.progress_stats.pack()
        
        self.progress_details = Label(progress_frame, text="", bg="#e8f4f8", 
                                      font=("Arial", 9))
        self.progress_details.pack()
        
        # Log display area
        log_frame = Frame(main_frame, bg="white", relief=SOLID, borderwidth=1)
        log_frame.pack(fill=BOTH, expand=True, padx=20, pady=20)
        
        # Text widget with scrollbar
        scrollbar = Scrollbar(log_frame)
        scrollbar.pack(side=RIGHT, fill=Y)
        
        self.log_text = Text(log_frame, height=30, width=90, yscrollcommand=scrollbar.set,
                             bg="black", fg="white", font=("Consolas", 10))
        self.log_text.pack(fill=BOTH, expand=True, padx=5, pady=5)
        scrollbar.config(command=self.log_text.yview)
        
        # Status bar
        self.status_var = StringVar(value="Ready - Load cookies to begin")
        status_bar = Label(main_frame, textvariable=self.status_var, 
                          bg="#0f2d3a", fg="white", anchor=W, relief=SUNKEN)
        status_bar.pack(side=BOTTOM, fill=X)
        
        self.log_message("Application started. Load cookies JSON file to begin.")

    def select_folder_location(self):
        """
        Open folder dialog when button is clicked.
        Returns selected folder path as string.
        """
        # Create hidden tkinter window
        root = tk.Tk()
        root.withdraw()  # Hide the main window
        root.attributes('-topmost', True)  # Bring dialog to front
        
        # Open folder dialog
        folder_path = filedialog.askdirectory(
            title="Select Folder for Excel File",
            initialdir="C:/"
        )
        
        # Clean up
        try:
            root.destroy()
        except:
            pass
        
        return folder_path if folder_path else ""


    def start_single_with_id(self):
        """Start automation for single account with specific date"""
        if not self.current_account:
            messagebox.showwarning("No Account", "Please select an account first!")
            return
        
        # Check if ID is loaded from cookies
        if not hasattr(self.current_account, 'get') or 'id' not in self.current_account:
            messagebox.showwarning("No ID", "No account ID found in loaded cookies!")
            return
        
        # Create dialog for date input
        dialog = Toplevel(self.root)
        dialog.title("Select Date Range")
        #dialog.geometry("400x200")
        dialog.minsize(400, 300)
        dialog.resizable(False, False)
        dialog.grab_set()  # Make dialog modal
        
        # Center the dialog
        dialog.transient(self.root)
        dialog.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width() - dialog.winfo_width()) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - dialog.winfo_height()) // 2
        dialog.geometry(f"+{x}+{y}")
        
        # Title
        Label(dialog, text=f"Date Range for {self.current_account['id']}", 
            font=("Arial", 12, "bold")).pack(pady=10)
        
        # Date frame
        date_frame = Frame(dialog)
        date_frame.pack(pady=20, padx=20, fill=BOTH)
        
        # From Date
        Label(date_frame, text="From Date:", anchor=W).grid(row=0, column=0, sticky=W, pady=5)
        self.from_date_var = StringVar(value="2025-12-17")
        from_entry = Entry(date_frame, textvariable=self.from_date_var, width=12)
        from_entry.grid(row=0, column=1, padx=5, pady=5)
        
        # To Date
        Label(date_frame, text="To Date:", anchor=W).grid(row=1, column=0, sticky=W, pady=5)
        self.to_date_var = StringVar(value="2025-12-31")
        to_entry = Entry(date_frame, textvariable=self.to_date_var, width=12)
        to_entry.grid(row=1, column=1, padx=5, pady=5)
        
        # Date format hint
        Label(date_frame, text="Format: YYYY-MM-DD", fg="gray", font=("Arial", 8)).grid(row=2, column=0, columnspan=2, pady=5)
        
        # Button frame
        button_frame = Frame(dialog)
        button_frame.pack(pady=10)
        
        def process_with_date():
            from_date = self.from_date_var.get()
            to_date = self.to_date_var.get()
            
            # Validate dates (simple validation)
            if not from_date or not to_date:
                messagebox.showwarning("Missing Date", "Please enter both dates!")
                return
            
            try:
                # Try to parse dates to ensure format is correct
                from datetime import datetime
                datetime.strptime(from_date, "%Y-%m-%d")
                datetime.strptime(to_date, "%Y-%m-%d")
            except ValueError:
                messagebox.showwarning("Invalid Date", "Please use YYYY-MM-DD format!")
                return
            
            dialog.destroy()
            self._start_single_with_date(from_date, to_date)
        
        def cancel_process():
            dialog.destroy()
        
        # tb.Button(button_frame, text="Start Processing", bootstyle="success",
        #         command=process_with_date, width=15).pack(side=LEFT, padx=5)
        # tb.Button(button_frame, text="Cancel", bootstyle="secondary",
        #         command=cancel_process, width=15).pack(side=LEFT, padx=5)
        # Make sure you have this setup:
        from tkinter import Button
        import ttkbootstrap as tb
        #from ttkbootstrap.constants import *

        # Then use:
        Button(button_frame, text="Start Processing",
            command=process_with_date,
            width=15).pack(side=LEFT, padx=5)

        Button(button_frame, text="Cancel",
            command=cancel_process,
            width=15).pack(side=LEFT, padx=5)

                    

    def _start_single_with_date(self, from_date, to_date):
        """Process single account with date range"""
        try:
            self.log_message(f"🚀 Starting single with ID: {self.current_account['id']}")
            self.log_message(f"📅 Date range: {from_date} to {to_date}")
            # Check if Runner supports date filtering
            if hasattr(self.runner, 'process_single_account'):
                # If runner has date support
                threading.Thread(
                    target=lambda: asyncio.run(
                        self.runner.process_single_account(
                            self.current_account,
                            #"C://Users//Ashutosh Mishra//Desktop//projects//rps//flipkart_automation//invoice_downloads",
                            from_date,
                            #to_date,
                        )
                    ),
                    daemon=True
                ).start()
            else:
                # Fallback: use regular processing but log dates
                self.log_message(f"⚠️ Runner doesn't support date filtering, proceeding without date filter")
                self.start_automation()
                
        except Exception as e:
            self.log_message(f"❌ Error starting process with date: {str(e)}")
            messagebox.showerror("Error", f"Failed to start processing:\n{str(e)}")

    def register_user(self):
        """Open browser for manual login and save cookies"""
        self.log_message("🧑‍💻 Register User: Opening browser for manual login")

        threading.Thread(
            target=lambda: asyncio.run(self._register_user_async()),
            daemon=True
        ).start()
    
    
    async def _register_user_async(self):
        from playwright.async_api import async_playwright
        import json, os, asyncio

        SAVE_FILE = r"C:\Users\Ashutosh Mishra\Desktop\projects\rps\cookies.json"

        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=False,
                args=["--start-maximized"]
            )

            context = await browser.new_context()
            page = await context.new_page()

            await page.goto(
                "https://www.flipkart.com/account/login",
                wait_until="load"
            )

            self.log_message("🔐 Please login manually using OTP.")
            self.log_message("⏳ Waiting for login to complete...")

            # ---------------- WAIT FOR LOGIN ----------------
            login_success = False
            timeout = 1000  # 10 minutes max
            start = asyncio.get_event_loop().time()

            while True:
                await asyncio.sleep(20)

                current_url = page.url.lower()

                # Condition 1: URL changed away from login
                if "login" not in current_url and "signin" not in current_url:
                    login_success = True
                    break

                # Condition 2: Cookies appeared
                cookies = await context.cookies()
                if any(c["name"] in ("SN", "at", "rt") for c in cookies):
                    login_success = True
                    break

                # Timeout safety
                if asyncio.get_event_loop().time() - start > timeout:
                    self.log_message("⏱️ Login timeout (10 minutes)")
                    break

            if not login_success:
                self.log_message("❌ Login not detected. Cookies not saved.")
                await browser.close()
                return

            # ---------------- SAVE COOKIES ----------------
            cookies = await context.cookies()
            cookie_string = "; ".join(
                f"{c['name']}={c['value']}" for c in cookies
            )

            await browser.close()

        # ---------------- UPDATE cookies.json ----------------
        if os.path.exists(SAVE_FILE):
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = {"ids": []}

        next_index = max([u.get("index", 0) for u in data["ids"]], default=0) + 1

        new_user = {
            "id": f"registered_{next_index}",
            "cookie": cookie_string
        }

        data["ids"].append(new_user)

        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)

        self.log_message("✅ User registered successfully")
        self.log_message("📁 cookies.json updated")




    
    def add_batch_controls(self):
        """Add batch processing controls to sidebar"""
        # Create a Frame for batch controls
        batch_frame = Frame(self.sidebar, bg="#0f2d3a", relief=SOLID, borderwidth=1)
        batch_frame.pack(pady=20, padx=10, fill=X)
        
        # Title
        Label(batch_frame, text="Batch Processing", bg="#0f2d3a", 
              fg="white", font=("Arial", 12, "bold")).pack(pady=5)
        
        # Worker count control
        worker_frame = Frame(batch_frame, bg="#0f2d3a")
        worker_frame.pack(fill=X, pady=5)
        
        Label(worker_frame, text="Workers:", bg="#0f2d3a", fg="white", width=8).pack(side=LEFT)
        
        self.worker_count = IntVar(value=5)
        worker_spinbox = Spinbox(worker_frame, from_=1, to=20, 
                                 textvariable=self.worker_count, width=5)
        worker_spinbox.pack(side=LEFT, padx=5)
        
        # Batch action buttons
        #self.start_batch_btn = tb.Button(batch_frame, text="Start Batch (All Users)", 
                                        #  command=self.start_batch_processing, 
                                        #  bootstyle="success", width=22)
        #self.start_batch_btn.pack(pady=5)
        
        self.stop_batch_btn = tb.Button(batch_frame, text="Stop Batch", 
                                        command=self.stop_batch_processing,
                                        bootstyle="danger", width=22, state=DISABLED)
        self.stop_batch_btn.pack(pady=5)
        
        # Test batch button
        # self.test_batch_btn = tb.Button(batch_frame, text="Test Batch (10 Users)", 
        #                                 command=lambda: self.start_batch_processing(test_mode=True),
        #                                 bootstyle="warning", width=22)
        # self.test_batch_btn.pack(pady=5)
        
        # Progress display in sidebar
        self.batch_progress_var = StringVar(value="Idle")
        Label(batch_frame, textvariable=self.batch_progress_var, bg="#0f2d3a", 
              fg="#90CAF9", wraplength=250).pack(pady=10)
    
    def log_message(self, message):
        """Add timestamped message to log"""
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(END, f"[{timestamp}] {message}\n")
        self.log_text.see(END)  # Auto-scroll to bottom
        self.root.update()
    
    def load_cookies_file(self):
        """Load cookies from JSON file"""
        file_path = filedialog.askopenfilename(
            title="Select Cookies JSON File",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        #file_path = "C:\\Users\\Ashutosh Mishra\\Desktop\\projects\\rps\cookies.json"
        #file_path = "C:\\Users\\Ashutosh Mishra\\Desktop\\projects\\rps\\cookies.json"
        if not file_path:
            return
            
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            if 'ids' in data:
                self.cookie_data = data['ids']
                self.log_message(f"Loaded {len(self.cookie_data)} accounts from {os.path.basename(file_path)}")
                
                # Populate dropdown
                accounts = [f"{acc['id']} (Index: {acc.get('index', 'N/A')})" 
                           for acc in self.cookie_data]
                self.account_combo['values'] = accounts
                
                if accounts:
                    self.account_combo.current(0)
                    self.on_account_select(None)
                
                self.cookie_path_var.set(os.path.basename(file_path))
                self.status_var.set(f"Loaded {len(self.cookie_data)} accounts")
                
            else:
                messagebox.showerror("Error", "Invalid JSON structure. Expected 'ids' array.")
                
        except Exception as e:
            self.log_message(f"ERROR loading cookies: {str(e)}")
            messagebox.showerror("Load Error", f"Failed to load cookies:\n{str(e)}")
    
    def on_account_select(self, event):
        """Update UI when account is selected"""
        selection = self.account_combo.current()
        if selection >= 0 and self.cookie_data:
            self.current_account = self.cookie_data[selection]
            account_info = f"ID: {self.current_account['id']}\n"
            account_info += f"Index: {self.current_account.get('index', 'N/A')}\n"
            account_info += f"Cookie length: {len(self.current_account.get('cookie', ''))} chars"
            self.account_info.config(text=account_info)
            self.log_message(f"Selected account: {self.current_account['id']}")
    
    def parse_cookie_string_to_dict(self, cookie_str):
        """Convert cookie string to dictionary for Playwright"""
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
            self.log_message(f"ERROR parsing cookie: {str(e)}")
            return []
    
    def start_automation(self):
        """Start automation in a separate thread"""
        if not self.current_account:
            messagebox.showwarning("No Account", "Please select an account first!")
            return
        
        # Pass current account to runner and start
        # FIXED: Changed from run_playwright to process_single_account
        threading.Thread(
            target=lambda: asyncio.run(self.runner.process_single_account(
                self.current_account, 
                "C://Users//Ashutosh Mishra//Desktop//projects//rps//flipkart_automation//invoice_downloads"
            )),
            daemon=True
        ).start()
    
    def test_login(self):
        """Quick test login - opens browser with cookies and keeps it open"""
        if not self.current_account:
            messagebox.showwarning("No Account", "Please select an account first!")
            return
        
        self.log_message("Testing login with selected account...")
        
        # Create async function to just open browser
        async def open_browser_only():
            try:
                # Import here to avoid circular imports
                from playwright.async_api import async_playwright
                
                async with async_playwright() as p:
                    # Launch browser in VISIBLE mode
                    browser = await p.chromium.launch(headless=False)
                    
                    # Create context
                    context = await browser.new_context()
                    
                    # Parse cookies from account
                    cookie_str = self.current_account.get('cookie', '')
                    if cookie_str:
                        cookies = []
                        pairs = cookie_str.split('; ')
                        for pair in pairs:
                            if '=' in pair:
                                name, value = pair.split('=', 1)
                                cookies.append({
                                    'name': name.strip(),
                                    'value': value.strip(),
                                    'domain': '.flipkart.com',
                                    'path': '/'
                                })
                        
                        # Add cookies to context
                        if cookies:
                            await context.add_cookies(cookies)
                            self.log_message(f"✅ Cookies injected for {self.current_account['id']}")
                    
                    # Open a page
                    page = await context.new_page()
                    
                    # Navigate to Flipkart (just to homepage, not orders page)
                    await page.goto("https://www.flipkart.com", wait_until='networkidle')
                    
                    self.log_message(f"✅ Browser opened for account: {self.current_account['id']}")
                    self.log_message("🔓 Browser will remain open. Close it manually when done.")
                    self.log_message("ℹ️ No automation will be performed - this is just for testing login.")
                    
                    # Keep browser open - wait indefinitely
                    # The browser will stay open until user closes it
                    try:
                        while True:
                            await asyncio.sleep(100)  # Check every second
                            if not await browser.is_connected():
                                break
                    except:
                        pass
                        
            except Exception as e:
                self.log_message(f"❌ Error opening browser: {str(e)}")
        
        # Start in a separate thread
        threading.Thread(
            target=lambda: asyncio.run(open_browser_only()),
            daemon=True
        ).start()
    
    def start_batch_processing(self, test_mode=False):
        """Start batch processing for all users"""
        if not self.cookie_data:
            messagebox.showwarning("No Data", "Please load cookies JSON first!")
            return
        
        if self.is_batch_running:
            self.log_message("⚠️ Batch already running!")
            return
        
        # Get accounts to process
        accounts_to_process = self.cookie_data
        if test_mode:
            accounts_to_process = self.cookie_data[:10]  # Test with first 10
            self.log_message(f"🧪 Test mode: Processing first 10 accounts")
        
        # Update UI
        self.is_batch_running = True
        #self.start_batch_btn.config(state=DISABLED)
        self.stop_batch_btn.config(state=NORMAL)
        #self.test_batch_btn.config(state=DISABLED)
        
        # Set worker count
        self.runner.worker_count = self.worker_count.get()
        
        # Start batch in background thread
        def run_batch():
            try:
                # Create new event loop for this thread
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                # Create download directory with timestamp
                from datetime import datetime
                timestamp = datetime.now().strftime("%Y%m%d_%H%M")
                download_dir = f"invoice_downloads/batch_{timestamp}"
                os.makedirs(download_dir, exist_ok=True)
                
                # Run batch
                result = loop.run_until_complete(
                    self.runner.process_batch(accounts_to_process, download_dir)
                )
                
                # Final summary
                self.log_message(f"📁 Files saved to: {download_dir}")
                self.log_message(f"🏁 Batch complete!")
                self.log_message(f"📈 Results: {result['processed']} succeeded, "
                               f"{result['skipped']} skipped, {result['failed']} failed")
                
            except Exception as e:
                self.log_message(f"❌ Batch error: {str(e)}")
            finally:
                # Reset UI
                self.is_batch_running = False
                #self.start_batch_btn.config(state=NORMAL)
                self.stop_batch_btn.config(state=DISABLED)
                #self.test_batch_btn.config(state=NORMAL)
                self.batch_progress_var.set("Batch completed")
                self.progress_stats.config(text="Batch completed")
        
        # Start thread
        self.batch_thread = threading.Thread(target=run_batch, daemon=True)
        self.batch_thread.start()
        
        total_accounts = len(accounts_to_process)
        self.log_message(f"🚀 Started batch for {total_accounts} users with {self.worker_count.get()} workers")
        self.status_var.set(f"Processing {total_accounts} accounts...")
        self.batch_progress_var.set(f"Processing: 0/{total_accounts}")
    

    def stop_batch_processing(self):
        if not self.is_batch_running:
            return
        
        self.runner.stop_processing = True  # Signal the runner to stop
        self.is_batch_running = False
        
        # UI cleanup
        #self.start_batch_btn.config(state=NORMAL)
        self.stop_batch_btn.config(state=DISABLED)
        self.log_message("🛑 STOP REQUESTED: Cleaning up current tasks...")
    
    def update_batch_progress(self, current, total, stats):
        """Update progress display"""
        progress_text = f"Processing: {current}/{total} ({(current/total*100):.1f}%)"
        self.batch_progress_var.set(progress_text)
        self.progress_stats.config(text=progress_text)
        
        if stats:
            details = f"✅ Success: {stats['success']} | ⚠️ Skipped: {stats['skipped']} | ❌ Failed: {stats['failed']}"
            self.progress_details.config(text=details)
        
        self.root.update()

    def process_specific_accounts(self, accounts,location, from_date = None, fetch_supercoins = None, otp = None):
        """Process specific accounts from ID Processor"""
        try:
            if not accounts:
                messagebox.showwarning("No Accounts", "No accounts to process!")
                return
            
            if self.is_batch_running:
                messagebox.showwarning("Already Running", "Batch processing is already running!")
                return
            
            # Update UI
            self.is_batch_running = True
            #self.start_batch_btn.config(state=DISABLED)
            self.stop_batch_btn.config(state=NORMAL)
            #self.test_batch_btn.config(state=DISABLED)
            
            # Set worker count
            self.runner.worker_count = self.worker_count.get()
            
            # Start processing in background thread
            def run_specific_batch():
                try:
                    # Create new event loop for this thread
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    
                    # Create download directory with timestamp
                    from datetime import datetime
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
                    #download_dir = f"invoice_downloads/specific_{timestamp}"
                    #os.makedirs(download_dir, exist_ok=True)
                    
                    #self.log_message(f"📁 Download directory: {download_dir}")
                    
                    # Run batch with specific accounts
                    result = loop.run_until_complete(
                        self.runner.process_batch(accounts, location, from_date, fetch_supercoins, otp)
                    )
                    
                    # Final summary
                    self.log_message(f"✅ Batch complete!")
                    self.log_message(f"📈 Results: {result['processed']} succeeded, "
                                f"{result['skipped']} skipped, {result['failed']} failed")
                    
                except Exception as e:
                    self.log_message(f"❌ Batch error: {str(e)}")
                finally:
                    # Reset UI
                    self.is_batch_running = False
                    #self.start_batch_btn.config(state=NORMAL)
                    self.stop_batch_btn.config(state=DISABLED)
                    #self.test_batch_btn.config(state=NORMAL)
                    self.batch_progress_var.set("Completed")
                    self.progress_stats.config(text="Completed")
            
            # Start thread
            thread = threading.Thread(target=run_specific_batch, daemon=True)
            thread.start()
            
            total_accounts = len(accounts)
            self.log_message(f"🚀 Started processing {total_accounts} specific accounts")
            self.status_var.set(f"Processing {total_accounts} accounts...")
            self.batch_progress_var.set(f"Processing: 0/{total_accounts}")
            
        except Exception as e:
            self.log_message(f"❌ Error starting specific batch: {str(e)}")
            self.is_batch_running = False
            ###self.start_batch_btn.config(state=NORMAL)
            self.stop_batch_btn.config(state=DISABLED)
            #self.test_batch_btn.config(state=NORMAL)