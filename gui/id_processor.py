import tkinter as tk
from tkinter import *
from tkinter import ttk, messagebox
import ttkbootstrap as tb
import traceback
from datetime import datetime, date
import calendar
from tkinter import filedialog

#################


import threading
import asyncio
import json
import os
from datetime import datetime, timedelta
import calendar
from automation.runner import Runner
class IDProcessor:
    def __init__(self, parent_frame, fms_app, sidebar_bg="#0f2d3a"):
        """
        ID Processing Panel - With dropdown for bill download options
        
        Args:
            parent_frame: The frame to pack this panel into
            fms_app: Reference to the main FMSApp instance
            sidebar_bg: Background color matching your UI
        """
        try:
            print("[DEBUG] IDProcessor initialized")
            self.fms_app = fms_app
            self.bg_color = sidebar_bg
            self.runner = Runner(fms_app)
            
            # Create the main panel frame
            self.panel_frame = Frame(parent_frame, bg=self.bg_color, relief=SOLID, borderwidth=1)
            
            # ID storage
            self.loaded_ids = []  # This stores the ID strings from paste dialog
            self.loaded_accounts = []  # This will store actual account objects from cookies
            self.id_list_expanded = False
            
            # Initialize date variables
            self.date_mode_var = tk.StringVar(value="single")
            self.current_date_type = "single"
            self.download_mode_var = tk.StringVar(value="by_id")
            self.download_location = None
            
            # Build the UI
            self.build_ui()
            
            # Pack the panel
            self.panel_frame.pack(pady=20, padx=10, fill=X)
            
        except Exception as e:
            print(f"[ERROR] IDProcessor init failed: {e}")
            import traceback
            traceback.print_exc()
    
    def build_ui(self):
        """Build the simplified UI"""
        try:
            # Title
            Label(self.panel_frame, text="📥 Download Bills", 
                bg=self.bg_color, fg="white", font=("Arial", 12, "bold")).pack(pady=4)
            
            # Download mode dropdown
            mode_frame = Frame(self.panel_frame, bg=self.bg_color)
            mode_frame.pack(pady=10)
            
            Label(mode_frame, text="Download Mode:", 
                  bg=self.bg_color, fg="white", font=("Arial", 10)).pack(side=tk.LEFT, padx=(0, 10))
            
            self.mode_combo = ttk.Combobox(
                mode_frame, 
                textvariable=self.download_mode_var,
                values=["Download Bill by ID", "Download SuperCoins By ID", "Download OTP of ID's"],#,  "Download Bill by Date"],
                state="readonly",
                width=22,
                font=("Arial", 10)
            )
            self.mode_combo.pack(side=tk.LEFT)
            self.mode_combo.set("Download Bill by ID")
            self.mode_combo.bind("<<ComboboxSelected>>", self.on_mode_changed)
            
            # ========== ID SECTION ==========
            self.id_section_frame = Frame(self.panel_frame, bg=self.bg_color)
            
            # ID count
            self.id_count_label = Label(self.id_section_frame, text="0 IDs loaded", 
                                    bg=self.bg_color, fg="#90CAF9", font=("Arial", 9))
            self.id_count_label.pack(pady=2)

            # ID load button
            tb.Button(self.id_section_frame, text="📋 Paste & Load IDs", 
                    command=self.open_id_input_dialog,
                    bootstyle="primary", width=22).pack(pady=8)
            
            # ========== DATE SECTION ==========
            self.date_section_frame = Frame(self.panel_frame, bg=self.bg_color)
            
            # Date mode selection (Single Date / Date Range)
            mode_frame = Frame(self.date_section_frame, bg=self.bg_color)
            mode_frame.pack(pady=10)
            
            # SINGLE DATE FRAME
            self.single_date_frame = Frame(self.date_section_frame, bg=self.bg_color)
            
            Label(self.single_date_frame, text="Select Date:", 
                bg=self.bg_color, fg="white").pack(pady=5)
            
            single_date_input_frame = Frame(self.single_date_frame, bg=self.bg_color)
            single_date_input_frame.pack()
            
            self.single_date_var = tk.StringVar()
            self.single_date_entry = Entry(
                single_date_input_frame,
                textvariable=self.single_date_var,
                bg="#1a3a4a",
                fg="white",
                width=15,
                font=("Arial", 10)
            )
            self.single_date_entry.pack(side=tk.LEFT, padx=(0, 5))
            
            tb.Button(
                single_date_input_frame,
                text="📅",
                command=lambda: self.open_calendar_picker("single"),
                bootstyle="info",
                width=3
            ).pack(side=tk.LEFT)
            
            # Set current date as default
            current_date = datetime.now().strftime("%Y-%m-%d")
            self.single_date_var.set(current_date)
            
            # DATE RANGE FRAME (initially hidden)
            self.range_date_frame = Frame(self.date_section_frame, bg=self.bg_color)
            
            # Start Date
            start_frame = Frame(self.range_date_frame, bg=self.bg_color)
            start_frame.pack(pady=5)
            
            Label(start_frame, text="Start Date:", 
                bg=self.bg_color, fg="white", width=10).pack(side=tk.LEFT, padx=(0, 10))
            
            self.start_date_var = tk.StringVar()
            self.start_date_entry = Entry(
                start_frame,
                textvariable=self.start_date_var,
                bg="#1a3a4a",
                fg="white",
                width=15,
                font=("Arial", 10)
            )
            self.start_date_entry.pack(side=tk.LEFT, padx=(0, 5))
            
            tb.Button(
                start_frame,
                text="📅",
                command=lambda: self.open_calendar_picker("start"),
                bootstyle="info",
                width=3
            ).pack(side=tk.LEFT)
            
            # End Date
            end_frame = Frame(self.range_date_frame, bg=self.bg_color)
            end_frame.pack(pady=5)
            
            Label(end_frame, text="End Date:", 
                bg=self.bg_color, fg="white", width=10).pack(side=tk.LEFT, padx=(0, 10))
            
            self.end_date_var = tk.StringVar()
            self.end_date_entry = Entry(
                end_frame,
                textvariable=self.end_date_var,
                bg="#1a3a4a",
                fg="white",
                width=15,
                font=("Arial", 10)
            )
            self.end_date_entry.pack(side=tk.LEFT, padx=(0, 5))
            
            tb.Button(
                end_frame,
                text="📅",
                command=lambda: self.open_calendar_picker("end"),
                bootstyle="info",
                width=3
            ).pack(side=tk.LEFT)
            
            # Set default dates for range
            self.start_date_var.set(current_date)
            self.end_date_var.set(current_date)
            
            # Show single date frame by Down
            self.single_date_frame.pack()
            
            self.button_frame = tb.Frame(self.panel_frame)
            self.button_frame.pack(pady=(10, 5))

            self.download_location_button = tb.Button(
                self.panel_frame,
                text="📂 Download Location",
                command=self.load_download_location,  # This calls the method
                bootstyle="info",
                width=22
            )
            self.download_location_button.pack(pady=(10, 5))
            
            # ========== DOWNLOAD BUTTON ==========
            self.download_button = tb.Button(
                self.panel_frame,
                text="⚡ Start Download",
                command=self.process_download,
                bootstyle="success",
                width=22
            )
            self.download_button.pack(pady=15)
            
            # Initially show ID section
            self.id_section_frame.pack()
            
        except Exception as e:
            print(f"[ERROR] UI build failed: {e}")
            import traceback
            traceback.print_exc()

    def load_download_location(self):
        """Select and save a folder location for downloads"""
        from tkinter import filedialog
        
        folder_path = filedialog.askdirectory(
            title="Select Download Folder",
            initialdir=self.download_location if hasattr(self, 'download_location') else "/"
        )
        if folder_path:  # Only update if user selected a folder (didn't cancel)
            self.download_location = folder_path
            #self.runner.download_location = self.download_location
            
    def on_mode_changed(self, event=None):
        """Handle download mode change"""
        mode = self.download_mode_var.get()
        
        # Hide both sections first
        self.id_section_frame.pack_forget()
        self.date_section_frame.pack_forget()

        
        if mode == "Download Bill by ID":
            # Show ID section and date section
            self.id_section_frame.pack()
            self.date_section_frame.pack()
            self.download_button.config(text="⚡ Download Bills by ID")
        elif mode == "Download SuperCoins By ID":
            # Show ID section and date section
            self.id_section_frame.pack()
            self.date_section_frame.pack()
            self.download_button.config(text="⚡ Download SuperCoins By ID")
        elif mode == "Download OTP of ID's":
            self.id_section_frame.pack()
            self.date_section_frame.pack()
            self.download_button.config(text ="⚡ Download OTP of ID's")
        
        else:  # Download Bill by Date
            # Show only date section
            self.date_section_frame.pack()
            self.download_button.config(text="⚡ Download Bills by Date")

    def toggle_date_mode(self):
        """Switch between single date and date range"""
        if self.date_mode_var.get() == "single":
            self.range_date_frame.pack_forget()
            self.single_date_frame.pack()
        else:
            self.single_date_frame.pack_forget()
            self.range_date_frame.pack()

    def open_id_input_dialog(self):
        """Open dialog to paste IDs"""
        try:
            # Create dialog window
            dialog = tk.Toplevel(self.panel_frame)
            dialog.title("Paste Product IDs")
            dialog.configure(bg=self.bg_color)
            dialog.resizable(False, False)
            
            # Center dialog
            x = self.panel_frame.winfo_rootx() + 100
            y = self.panel_frame.winfo_rooty() + 100
            dialog.geometry(f"400x300+{x}+{y}")
            
            # Make dialog modal
            dialog.transient(self.panel_frame)
            dialog.grab_set()
            
            # Title label
            title_label = tk.Label(
                dialog, 
                text="📋 Paste Product IDs", 
                bg=self.bg_color, 
                fg="white", 
                font=("Arial", 12, "bold")
            )
            title_label.pack(pady=10)
            
            # Instruction label
            instruction_label = tk.Label(
                dialog,
                text="Enter one ID per line:",
                bg=self.bg_color,
                fg="#90CAF9",
                font=("Arial", 9)
            )
            instruction_label.pack(pady=5)
            
            # Create text frame with scrollbar
            text_frame = tk.Frame(dialog, bg=self.bg_color)
            text_frame.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)
            
            # Add scrollbar
            scrollbar = tk.Scrollbar(text_frame)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            
            # Create text widget
            id_text_widget = tk.Text(
                text_frame,
                height=8,
                width=40,
                bg="#2b3e50",
                fg="white",
                font=("Arial", 10),
                yscrollcommand=scrollbar.set
            )
            id_text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            scrollbar.config(command=id_text_widget.yview)
            
            # Set focus to text widget
            id_text_widget.focus_set()
            
            # Button frame
            button_frame = tk.Frame(dialog, bg=self.bg_color)
            button_frame.pack(pady=10)
            
            # Clear button
            clear_btn = tb.Button(
                button_frame,
                text="Clear",
                command=lambda: id_text_widget.delete("1.0", tk.END),
                bootstyle="warning",
                width=10
            )
            clear_btn.pack(side=tk.LEFT, padx=5)
            
            # Load button
            load_btn = tb.Button(
                button_frame,
                text="Load IDs",
                command=lambda: self.load_ids_from_text(id_text_widget, dialog),
                bootstyle="primary",
                width=10
            )
            load_btn.pack(side=tk.LEFT, padx=5)
            
            # Cancel button
            cancel_btn = tb.Button(
                button_frame,
                text="Cancel",
                command=dialog.destroy,
                bootstyle="secondary",
                width=10
            )
            cancel_btn.pack(side=tk.LEFT, padx=5)
            
            # Bind Enter key to load IDs
            dialog.bind('<Return>', lambda e: self.load_ids_from_text(id_text_widget, dialog))
            
            # Bind Escape key to close
            dialog.bind('<Escape>', lambda e: dialog.destroy())
            
        except Exception as e:
            print(f"[ERROR] Failed to open ID dialog: {e}")
            import traceback
            traceback.print_exc()

    def load_ids_from_text(self, text_widget, dialog):
        """Load IDs from text widget and close dialog"""
        try:
            # Get text from widget
            ids_text = text_widget.get("1.0", tk.END).strip()
            
            if not ids_text:
                print("[INFO] No IDs entered")
                dialog.destroy()
                return
            
            # Split by newlines and clean
            ids_list = [id.strip() for id in ids_text.split('\n') if id.strip()]
            
            # Store in instance variable
            self.loaded_ids = ids_list
            
            # Find matching accounts from cookie data
            self.find_matching_accounts(ids_list)
            
            # Update ID count label
            count = len(self.loaded_accounts)
            self.id_count_label.config(text=f"{count} IDs loaded")
            
            print(f"[DEBUG] Loaded {len(ids_list)} IDs, found {count} matching accounts")
            
            # Show success message
            if count > 0:
                print(f"[SUCCESS] Successfully loaded {count} matching accounts")
            else:
                print(f"[WARNING] No matching accounts found for the provided IDs")
            
            # Close dialog
            dialog.destroy()
            
        except Exception as e:
            print(f"[ERROR] Failed to load IDs: {e}")

    def find_matching_accounts(self, id_list):
        """Find accounts from cookie data that match the provided IDs"""
        self.loaded_accounts = []
        
        if not hasattr(self.fms_app, 'cookie_data') or not self.fms_app.cookie_data:
            print("[WARNING] No cookie data loaded in FMSApp")
            return
        
        for id_str in id_list:
            # Try to find exact match
            matching_accounts = [acc for acc in self.fms_app.cookie_data 
                                if id_str.lower() in acc['id'].lower()]
            
            if matching_accounts:
                self.loaded_accounts.extend(matching_accounts)
            else:
                print(f"[WARNING] No account found for ID: {id_str}")

    def open_calendar_picker(self, date_type):
        """Open calendar picker for specific date field"""
        self.current_date_type = date_type
        
        # Create popup
        popup = tk.Toplevel(self.panel_frame)
        popup.title(f"Select {date_type.capitalize()} Date")
        popup.configure(bg="#2b3e50")
        popup.resizable(False, False)
        
        # Center popup
        x = self.panel_frame.winfo_rootx() + 50
        y = self.panel_frame.winfo_rooty() + 50
        popup.geometry(f"300x350+{x}+{y}")
        
        # Make modal
        popup.transient(self.panel_frame)
        popup.grab_set()
        
        # Header with month/year
        header_frame = Frame(popup, bg="#1a3a4a", pady=10)
        header_frame.pack(fill=tk.X)
        
        current = datetime.now()
        self.cal_year = current.year
        self.cal_month = current.month
        
        # Month/year label
        self.month_year_label = Label(
            header_frame,
            text=f"{current.strftime('%B %Y')}",
            bg="#1a3a4a",
            fg="white",
            font=("Arial", 12, "bold")
        )
        self.month_year_label.pack()
        
        # Navigation buttons
        nav_frame = Frame(header_frame, bg="#1a3a4a")
        nav_frame.pack(pady=5)
        
        tb.Button(nav_frame, text="◀", 
                command=lambda: self.change_cal_month(-1, popup),
                bootstyle="dark", width=3).pack(side=tk.LEFT, padx=5)
        
        tb.Button(nav_frame, text="Today", 
                command=lambda: self.select_today(popup),
                bootstyle="success", width=8).pack(side=tk.LEFT, padx=5)
        
        tb.Button(nav_frame, text="▶", 
                command=lambda: self.change_cal_month(1, popup),
                bootstyle="dark", width=3).pack(side=tk.LEFT, padx=5)
        
        # Days header
        days_frame = Frame(popup, bg="#2b3e50")
        days_frame.pack(pady=10)
        
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        for i, day in enumerate(days):
            lbl = Label(
                days_frame,
                text=day,
                bg="#2b3e50",
                fg="#90CAF9",
                font=("Arial", 9),
                width=6
            )
            lbl.grid(row=0, column=i, padx=1, pady=1)
        
        # Calendar grid
        self.cal_grid_frame = Frame(popup, bg="#2b3e50")
        self.cal_grid_frame.pack()
        
        self.update_calendar_grid(popup)
        
        # Bind escape key
        popup.bind('<Escape>', lambda e: popup.destroy())

    def update_calendar_grid(self, popup):
        """Update the calendar grid"""
        # Clear grid
        for widget in self.cal_grid_frame.winfo_children():
            widget.destroy()
        
        # Get month calendar
        cal = calendar.monthcalendar(self.cal_year, self.cal_month)
        
        # Update month/year label
        month_name = calendar.month_name[self.cal_month]
        self.month_year_label.config(text=f"{month_name} {self.cal_year}")
        
        # Get selected date based on date type
        selected_date = None
        date_var = None
        
        if self.current_date_type == "single":
            date_var = self.single_date_var
        elif self.current_date_type == "start":
            date_var = self.start_date_var
        elif self.current_date_type == "end":
            date_var = self.end_date_var
        
        if date_var and date_var.get():
            try:
                selected_date = datetime.strptime(date_var.get(), "%Y-%m-%d").date()
            except:
                pass
        
        # Create day buttons
        for week_num, week in enumerate(cal):
            for day_num, day in enumerate(week):
                if day != 0:
                    # Check if selected
                    is_selected = False
                    if selected_date:
                        is_selected = (self.cal_year == selected_date.year and 
                                    self.cal_month == selected_date.month and 
                                    day == selected_date.day)
                    
                    # Check if today
                    today = datetime.now().date()
                    is_today = (self.cal_year == today.year and 
                            self.cal_month == today.month and 
                            day == today.day)
                    
                    # Button style
                    style = "primary" if is_selected else "success" if is_today else "dark"
                    
                    # Create button
                    btn = tb.Button(
                        self.cal_grid_frame,
                        text=str(day),
                        command=lambda d=day: self.select_date_from_calendar(d, popup),
                        bootstyle=style,
                        width=6
                    )
                    btn.grid(row=week_num, column=day_num, padx=1, pady=1)

    def change_cal_month(self, delta, popup):
        """Change calendar month"""
        self.cal_month += delta
        if self.cal_month > 12:
            self.cal_month = 1
            self.cal_year += 1
        elif self.cal_month < 1:
            self.cal_month = 12
            self.cal_year -= 1
        
        self.update_calendar_grid(popup)

    def select_today(self, popup):
        """Select today's date"""
        today = datetime.now()
        self.cal_year = today.year
        self.cal_month = today.month
        self.select_date_from_calendar(today.day, popup)

    def select_date_from_calendar(self, day, popup):
        """Select date from calendar"""
        selected_date = f"{self.cal_year}-{self.cal_month:02d}-{day:02d}"
        
        # Update the appropriate date variable
        if self.current_date_type == "single":
            #self.single_date_var.set(selected_date)
            self.start_date_var.set(selected_date)
        elif self.current_date_type == "start":
            self.start_date_var.set(selected_date)
        elif self.current_date_type == "end":
            self.end_date_var.set(selected_date)
        
        popup.destroy()
        print(f"[DEBUG] {self.current_date_type.capitalize()} date selected: {selected_date}")

    def get_selected_dates(self):
        """Get selected dates, returns tuple (single_date, start_date, end_date)"""
        if self.date_mode_var.get() == "single":
            single_date = self.single_date_var.get().strip()
            if single_date:
                print(f"[DEBUG] Single date selected: {single_date}")
                return (single_date, None, None)
            else:
                print("[DEBUG] Single date field is empty")
                return (None, None, None)
        else:
            start_date = self.start_date_var.get().strip()
            end_date = self.end_date_var.get().strip()
            
            if start_date and end_date:
                print(f"[DEBUG] Date range selected: {start_date} to {end_date}")
                return (None, start_date, end_date)
            elif start_date and not end_date:
                print(f"[DEBUG] Only start date selected: {start_date}")
                return (None, start_date, None)
            elif not start_date and end_date:
                print(f"[DEBUG] Only end date selected: {end_date}")
                return (None, None, end_date)
            else:
                print("[DEBUG] Date range fields are empty")
                return (None, None, None)

    def download_otp_by_id(self, single_date):
        """Download otp's for specific IDs"""
        try:
            # Get accounts (not just ID strings)
            accounts = self.loaded_accounts
            
            if not accounts:
                from tkinter import messagebox
                messagebox.showwarning("No Accounts", 
                    "No matching accounts found! Please check:\n"
                    "1. Load cookie data first\n"
                    "2. Enter correct account IDs\n"
                    "3. Click 'Load IDs' button")
                return
            self.fms_app.process_specific_accounts(accounts,location = str(self.download_location),otp = True)
        except Exception as e:
            print(f"[ERROR] Failed to download bills by ID: {e}")
            import traceback
            traceback.print_exc()

    def process_download(self):
        """Handle download based on selected mode"""
        try:
            mode = self.download_mode_var.get()
            single_date, start_date, end_date = self.get_selected_dates()
            download_location = self.download_location
            
            if not download_location:
                from tkinter import messagebox
                messagebox.showwarning("No Download Location", 
                    "Download location not selected! Please:\n"
                    "1. Click 'Download Location' button\n"
                    "2. Select a valid folder\n"
                    "3. Try downloading again")
                return
            #self.runner.download_location = self.download_location
            #self.runner.download_location = str(download_location)
            if mode == "Download Bill by ID":
                # Download bills by ID with date range
                self.download_bills_by_id(single_date, start_date, end_date)
            elif mode == "Download SuperCoins By ID":
                # Download bills by ID with date range
                self.download_supercoins_by_id()
            elif mode == "Download OTP of ID's":
                self.download_otp_by_id(single_date)
            else:  # Download Bill by Date
                # Download bills by date range only
                self.download_bills_by_date(single_date, start_date, end_date)
                
        except Exception as e:
            print(f"[ERROR] Failed to process download: {e}")
            import traceback
            traceback.print_exc()

    def download_supercoins_by_id(self):
        """Download bills for specific IDs in date range"""
        try:
            # Get accounts (not just ID strings)
            accounts = self.loaded_accounts
            
            if not accounts:
                from tkinter import messagebox
                messagebox.showwarning("No Accounts", 
                    "No matching accounts found! Please check:\n"
                    "1. Load cookie data first\n"
                    "2. Enter correct account IDs\n"
                    "3. Click 'Load IDs' button")
                return
            #self.fms_app.download_location = str(self.download_location)
            location = str(self.download_location)
            self.fms_app.process_specific_accounts(accounts, location,fetch_supercoins= True, )
        except Exception as e:
            print(f"[ERROR] Failed to download bills by ID: {e}")
            import traceback
            traceback.print_exc()
    def download_bills_by_id(self, single_date, start_date=None, end_date = None):
        """Download bills for specific IDs in date range"""
        try:
            # Get accounts (not just ID strings)
            accounts = self.loaded_accounts
            
            if not accounts:
                from tkinter import messagebox
                messagebox.showwarning("No Accounts", 
                    "No matching accounts found! Please check:\n"
                    "1. Load cookie data first\n"
                    "2. Enter correct account IDs\n"
                    "3. Click 'Load IDs' button")
                return
            # Create date string for directory name
            start_date = single_date
            if start_date and end_date:
                date_str = f"{start_date}_to_{end_date}"
            elif start_date:
                date_str = f"{start_date}_onwards"
            elif end_date:
                date_str = f"upto_{end_date}"
            else:
                date_str = "all_dates"
            
            # Create download directory
            # download_dir = f"invoice_downloads/by_id_{date_str}_{datetime.now().strftime('%Y%m%d_%H%M')}"
            # os.makedirs(download_dir, exist_ok=True)
            
            # Log start
            self.fms_app.log_message(f"🚀 Starting bill download for {len(accounts)} accounts")
            self.fms_app.log_message(f"📅 Date filter: {date_str}")
            #self.fms_app.log_message(f"📁 Saving to: {download_dir}")
            self.fms_app.process_specific_accounts(accounts, str(self.download_location), start_date)
                
        except Exception as e:
            print(f"[ERROR] Failed to download bills by ID: {e}")
            import traceback
            traceback.print_exc()

    def download_bills_by_date(self, single_date, start_date, end_date):
        """Download bills for all users in date range"""
        try:
            # Check if cookie data is loaded
            if not hasattr(self.fms_app, 'cookie_data') or not self.fms_app.cookie_data:
                from tkinter import messagebox
                messagebox.showwarning("No Data", "Please load cookie data first!")
                return
            
            # Get all accounts
            accounts = self.fms_app.cookie_data
            
            # Create date string for directory name
            if single_date:
                date_str = single_date
            elif start_date and end_date:
                date_str = f"{start_date}_to_{end_date}"
            elif start_date:
                date_str = f"{start_date}_onwards"
            elif end_date:
                date_str = f"upto_{end_date}"
            else:
                date_str = "all_dates"
            
            # Create download directory
            download_dir = f"invoice_downloads/by_date_{date_str}_{datetime.now().strftime('%Y%m%d_%H%M')}"
            os.makedirs(download_dir, exist_ok=True)
            
            # Log start
            self.fms_app.log_message(f"🚀 Starting bill download for ALL users ({len(accounts)} accounts)")
            self.fms_app.log_message(f"📅 Date filter: {date_str}")
            self.fms_app.log_message(f"📁 Saving to: {download_dir}")
            self.fms_app.process_specific_accounts(accounts)
                
        except Exception as e:
            print(f"[ERROR] Failed to download bills by date: {e}")
            import traceback
            traceback.print_exc()

    def start_custom_batch(self, accounts, download_dir):
        """Start custom batch processing"""
        try:
            # Disable download button while processing
            self.download_button.config(state=tk.DISABLED)
            original_text = self.download_button.cget("text")
            self.download_button.config(text="⏳ Processing...")
            
            def run_batch():
                try:
                    # Create new event loop for this thread
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    
                    # Run batch
                    result = loop.run_until_complete(
                        self.fms_app.runner.process_batch(accounts, download_dir)
                    )
                    
                    # Final summary
                    self.fms_app.log_message(f"✅ Batch complete!")
                    self.fms_app.log_message(f"📈 Results: {result['processed']} succeeded, "
                                            f"{result['skipped']} skipped, {result['failed']} failed")
                    
                except Exception as e:
                    self.fms_app.log_message(f"❌ Batch error: {str(e)}")
                finally:
                    # Reset UI
                    self.download_button.config(state=tk.NORMAL, text=original_text)
            
            # Start thread
            thread = threading.Thread(target=run_batch, daemon=True)
            thread.start()
            
        except Exception as e:
            print(f"[ERROR] Failed to start custom batch: {e}")
            self.download_button.config(state=tk.NORMAL)

    # Add this helper method to filter accounts by date (if needed in the future)
    def filter_accounts_by_date(self, accounts, date_filter):
        """Filter accounts based on some date criteria (if you have date info in accounts)"""
        # This is a placeholder - implement based on your actual data structure
        filtered_accounts = []
        for account in accounts:
            # Example: Check if account has date field that matches filter
            # You'll need to adjust this based on your actual data
            if 'date' in account:
                account_date = datetime.strptime(account['date'], "%Y-%m-%d").date()
                if date_filter(account_date):  # date_filter is a function you define
                    filtered_accounts.append(account)
            else:
                # If no date info, include all
                filtered_accounts.append(account)
        return filtered_accounts