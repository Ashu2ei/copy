# main.py - 10-MINUTE LOCAL TRIAL SYSTEM
import os
import sys
import hashlib
import json
from datetime import datetime, timedelta
import tkinter as tk
from tkinter import messagebox, simpledialog
import ttkbootstrap as tb
import subprocess
import platform

# ===================== 10-MINUTE LOCAL LICENSING =====================

def get_hardware_id():
    """Generate a unique ID for this computer"""
    hw_info = ""
    
    # Get computer name
    hw_info += os.environ.get('COMPUTERNAME', '') or os.environ.get('HOSTNAME', '')
    
    # Get volume serial (Windows)
    if platform.system() == "Windows":
        try:
            output = subprocess.check_output("wmic diskdrive where index=0 get serialnumber", 
                                           shell=True, stderr=subprocess.DEVNULL)
            serial = output.decode().split('\n')[1].strip()
            hw_info += serial
        except:
            hw_info += "default123"
    
    # Create a short hash
    # hw_hash = hashlib.md5(hw_info.encode()).hexdigest()[:12].upper()
    hw_hash = hashlib.md5(hw_info.encode()).hexdigest()[:12].upper()
    return hw_hash

def create_10min_license_key(hardware_id):
    """YOU run this to create a 10-minute license key"""
    # License valid for 10 minutes from generation time
    expiry_time = datetime.now() + timedelta(minutes=10)
    
    # Create license string: hardware_id + expiry timestamp
    expiry_timestamp = int(expiry_time.timestamp())
    license_str = f"{hardware_id}|{expiry_timestamp}|FLIPKART10MIN"
    
    # Generate key
    license_key = hashlib.sha256(license_str.encode()).hexdigest()[:16].upper()
    
    # Format nicely: XXXX-XXXX-XXXX-XXXX
    formatted_key = '-'.join([license_key[i:i+4] for i in range(0, 16, 4)])
    return formatted_key, expiry_time

# def validate_10min_license(entered_key):
#     """Validates 10-minute license key on user's computer"""
#     try:
#         # Remove dashes if user entered them
#         all_data = entered_key.split("-")
#         clean_key = all_data[0]#entered_key.replace('-', '')
#         time_noted = all_data[1]
        
#         # Get this computer's hardware ID
#         current_hw_id = get_hardware_id()
        
#         # Current time
#         current_time = datetime.now()
#         #breakpoint()
#         # Check for a valid expiry within a reasonable window
#         # (check timestamps from now to 60 minutes ahead, in 1-minute increments)
#         for minutes_ahead in range(61):  # 0 to 60 minutes
#             test_expiry = current_time + timedelta(minutes=minutes_ahead)
#             expiry_timestamp = int(test_expiry.timestamp())
            
#             #license_str = f"{current_hw_id}|{expiry_timestamp}|FLIPKART10MIN"
#             #license_str = f"{current_hw_id}|FLIPKART10MIN"
#             hour_suffix = datetime.now().strftime("%Y%m%d%H")
#             license_str = f"{current_hw_id}|{hour_suffix}|FLIPKART10MIN"
#             test_key = hashlib.sha256(license_str.encode()).hexdigest()[:16].upper()
#             breakpoint()
#             if test_key == clean_key:
#                 # Valid license found! Check if expired
#                 time_left = test_expiry - current_time
#                 seconds_left = time_left.total_seconds()
                
#                 if seconds_left > 0:
#                     mins_left = int(seconds_left // 60)
#                     secs_left = int(seconds_left % 60)
#                     return True, f"Trial active! Time left: {mins_left}:{secs_left:02d}"
#                 else:
#                     return False, "Trial expired (10 minutes used up)"
        
#         return False, "Invalid license key for this computer"
        
#     except Exception as e:
#         return False, f"Validation error: {str(e)}"
def validate_10min_license(entered_key):
    """Validates 10-minute license key on user's computer"""
    try:
        # Split into KEY-TIMESTAMP
        all_data = entered_key.split("-")
        clean_key = all_data[0]
        time_noted = all_data[1]  # User's timestamp
        
        # Get hardware ID
        current_hw_id = get_hardware_id()
        
        # Convert user's timestamp to datetime and get hour suffix
        user_time = datetime.fromtimestamp(int(time_noted))
        hour_suffix = user_time.strftime("%Y%m%d%H")
        
        # Create license string with USER'S hour suffix
        license_str = f"{current_hw_id}|FLIPKART10MIN"
        test_key = hashlib.sha256(license_str.encode()).hexdigest()[:16].upper()
        
        # Check if key matches
        breakpoint()
        if test_key == clean_key:
            # Valid license - add 10 minutes from current time
            current_time = datetime.now()
            expiry_time = current_time + timedelta(minutes=10)
            time_left = expiry_time - current_time
            seconds_left = time_left.total_seconds()
            
            if seconds_left > 0:
                mins_left = int(seconds_left // 60)
                secs_left = int(seconds_left % 60)
                return True, f"Trial active! Time left: {mins_left}:{secs_left:02d}"
            else:
                return False, "Trial expired"
        
        return False, "Invalid license key for this computer"
        
    except Exception as e:
        return False, f"Validation error: {str(e)}"

def check_and_activate_10min_trial():
    """Main 10-minute trial check"""
    license_file = "fk_10min_trial.key"
    
    # Check if already activated and still valid
    if os.path.exists(license_file):
        try:
            with open(license_file, 'r') as f:
                saved_key = f.read().strip()
            
            valid, message = validate_10min_license(saved_key)
            if valid:
                print(f"✓ {message}")
                return True
            else:
                # Trial expired
                os.remove(license_file)
                messagebox.showerror("Trial Expired", 
                                   "⏰ Your 10-minute trial has ended!\n\n"
                                   "Please contact the developer for a new trial key.")
                sys.exit(0)
        except:
            pass
    
    # No valid trial found, ask for activation
    root = tk.Tk()
    root.withdraw()
    
    # Show hardware ID to user
    hw_id = get_hardware_id()
    
    user_choice = messagebox.askyesno(
        "10-Minute Trial Activation",
        f"🖥️ Hardware ID: {hw_id}\n\n"
        "This tool requires activation for a 10-minute trial.\n"
        "Send this Hardware ID to the developer to get your trial key.\n\n"
        "Do you have a trial key to enter now?"
    )
    
    if not user_choice:
        # User doesn't have key yet
        messagebox.showinfo(
            "Contact Developer",
            f"Please send this Hardware ID to the developer:\n\n"
            f"{hw_id}\n\n"
            "You will receive a 10-minute trial key."
        )
        sys.exit(0)
    
    # Ask for trial key
    trial_key = simpledialog.askstring(
        "Enter Trial Key",
        "Enter your 10-minute trial key (format: XXXX-XXXX-XXXX-XXXX):",
        parent=root
    )
    root.destroy()
    
    if not trial_key:
        messagebox.showerror("Activation Failed", "No trial key entered.")
        sys.exit(0)
    
    # Validate the trial key
    valid, message = validate_10min_license(trial_key)
    
    if valid:
        # Save the valid key
        with open(license_file, 'w') as f:
            f.write(trial_key)
        
        # Show success with time remaining
        mins_left = 10  # Starts with 10 minutes
        messagebox.showinfo(
            "Trial Activated!",
            f"✅ {message}\n\n"
            "Your 10-minute trial has started.\n"
            "The tool will automatically close when time expires."
        )
        return True
    else:
        messagebox.showerror("Activation Failed", message)
        sys.exit(0)

# ===================== PATH SETUP =====================
if getattr(sys, 'frozen', False):
    base_path = sys._MEIPASS
else:
    base_path = os.path.dirname(os.path.abspath(__file__))

playwright_path = os.path.join(base_path, "_internal", "ms-playwright")
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = playwright_path

# ===================== MAIN PROGRAM =====================
if __name__ == "__main__":
    # 1. Check 10-minute trial
    if not check_and_activate_10min_trial():
        sys.exit(0)
    
    # 2. Trial valid, continue with your app
    from gui.fms_app import FMSApp
    
    root = tb.Window(themename="flatly")
    app = FMSApp(root)
    root.mainloop()