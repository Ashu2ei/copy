# test_30day_fix.py - Test the 30-day license system
import hashlib
import time
from datetime import datetime, timedelta

def test_key_generation():
    """Test if keys are generated and validated correctly"""
    
    print("\n" + "="*60)
    print("🧪 TEST: 30-DAY LICENSE SYSTEM")
    print("="*60)
    
    # Simulate hardware ID (use a real one from your system)
    hw_id = "TEST12345678"  # Replace with actual hardware ID
    
    # Step 1: Generate a key (as developer)
    print("\n1. GENERATING KEY (Developer side):")
    print("-"*40)
    
    current_timestamp = int(time.time())
    expiry_timestamp = current_timestamp + (30 * 86400)  # 30 days
    
    license_str = f"{hw_id}|{expiry_timestamp}|FLIPKART30DAY"
    generated_key = hashlib.sha256(license_str.encode()).hexdigest()[:16].upper()
    
    print(f"Hardware ID: {hw_id}")
    print(f"Current timestamp: {current_timestamp}")
    print(f"Expiry timestamp: {expiry_timestamp}")
    print(f"Expiry date: {datetime.fromtimestamp(expiry_timestamp)}")
    print(f"License string: '{license_str}'")
    print(f"Generated key: {generated_key}")
    
    # Step 2: Validate the key (as user)
    print("\n2. VALIDATING KEY (User side):")
    print("-"*40)
    
    # Simulate validation
    clean_key = generated_key  # User enters this
    
    # Try to validate
    found = False
    for days_ahead in range(61):  # 0 to 60 days
        test_timestamp = current_timestamp + (days_ahead * 86400)
        test_license_str = f"{hw_id}|{test_timestamp}|FLIPKART30DAY"
        test_key = hashlib.sha256(test_license_str.encode()).hexdigest()[:16].upper()
        
        if test_key == clean_key:
            found = True
            print(f"✅ MATCH FOUND at Day {days_ahead}")
            print(f"   Expected key: {clean_key}")
            print(f"   Test key: {test_key}")
            print(f"   License string: '{test_license_str}'")
            break
    
    if not found:
        print(f"❌ NO MATCH FOUND!")
        
        # Check common issues
        print("\n3. TROUBLESHOOTING:")
        print("-"*40)
        
        # Issue 1: Different hardware ID?
        print(f"a) Check Hardware ID matches:")
        print(f"   Generator used: {hw_id}")
        
        # Issue 2: Different license string format?
        print(f"\nb) Check license string format:")
        print(f"   Expected: 'HWID|TIMESTAMP|FLIPKART30DAY'")
        print(f"   Generated: '{license_str}'")
        
        # Issue 3: Different timestamp?
        print(f"\nc) Check timestamp range:")
        for offset in [-1, 0, 1]:  # Check day before, same day, day after
            test_ts = current_timestamp + (offset * 86400)
            test_str = f"{hw_id}|{test_ts}|FLIPKART30DAY"
            test_key = hashlib.sha256(test_str.encode()).hexdigest()[:16].upper()
            date_str = datetime.fromtimestamp(test_ts).strftime('%Y-%m-%d')
            print(f"   {date_str}: {test_key}")

def check_actual_issue():
    """Check what's wrong with your current setup"""
    print("\n" + "="*60)
    print("🔍 DIAGNOSE YOUR CURRENT ISSUE")
    print("="*60)
    
    # Get actual hardware ID from your system
    from main import get_hardware_id
    actual_hw_id = get_hardware_id()
    print(f"Your actual Hardware ID: {actual_hw_id}")
    
    # Generate a test key NOW
    current_timestamp = int(time.time())
    expiry_timestamp = current_timestamp + (30 * 86400)
    
    license_str = f"{actual_hw_id}|{expiry_timestamp}|FLIPKART30DAY"
    test_key = hashlib.sha256(license_str.encode()).hexdigest()[:16].upper()
    
    print(f"\nIf you generate a key RIGHT NOW:")
    print(f"Hardware ID: {actual_hw_id}")
    print(f"Timestamp: {current_timestamp}")
    print(f"License string: '{license_str}'")
    print(f"Key would be: {test_key}")
    
    print(f"\nTake this key and enter it in your main.py")
    print("It should work if everything is set up correctly.")

if __name__ == "__main__":
    test_key_generation()
    check_actual_issue()