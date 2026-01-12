# generate_10min_key.py - Run this on YOUR computer
import hashlib
from datetime import datetime, timedelta

def create_10min_trial_key(hardware_id):
    """Generate 10-minute trial key for a specific hardware ID"""
    # License valid for 10 minutes from NOW
    #expiry_time = datetime.now() + timedelta(minutes=10)
    #expiry_timestamp = int(expiry_time.timestamp())
    
    # Create license string
    #license_str = f"{hardware_id}|{expiry_timestamp}|FLIPKART10MIN"
    import datetime
    hour_suffix = datetime.datetime.now().strftime("%Y%m%d%H")
    hardware_id = 'COD77BBE0ACE'
    license_str = f"{hardware_id}|FLIPKART10MIN"
    # Generate key
    print(license_str)
    license_key = hashlib.sha256(license_str.encode()).hexdigest()[:16].upper()
    print(license_key)
    from datetime import datetime
    current_timestamp = str(int(datetime.now().timestamp()))[:10]
    result = f"{license_key}-{current_timestamp}"
    # Format nicely: XXXX-XXXX-XXXX-XXXX
    #formatted_key = '-'.join([result[i:i+4] for i in range(0, 16, 4)])
    # Display information
    print("=" * 50)
    print("🎯 10-MINUTE TRIAL KEY GENERATOR")
    print("=" * 50)
    print(f"Hardware ID: {hardware_id}")
    print(f"Generated at: {datetime.now().strftime('%H:%M:%S')}")
    #print(f"Expires at: {expiry_time.strftime('%H:%M:%S')}")
    print(f"Valid for: 10 minutes")
    print(f"\nTRIAL KEY: {result}")
    print("=" * 50)
    
    return result

if __name__ == "__main__":
    print("\n=== FLIPKART AUTOMATION - 10-MINUTE TRIAL ===")
    
    # Get hardware ID from customer
    hw_id = input("\nEnter customer's Hardware ID: ").strip().upper()
    
    if not hw_id or len(hw_id) != 12:
        print("❌ Error: Hardware ID should be 12 characters (e.g., C3B7A8912F4D)")
    else:
        # Generate the 10-minute trial key
        key = create_10min_trial_key(hw_id)
        
        print("\n📋 INSTRUCTIONS:")
        print("1. Send this key to your customer")
        print("2. They must enter it within 10 minutes")
        print("3. Timer starts from the moment they activate")
        print("4. After 10 minutes, the tool will stop working")