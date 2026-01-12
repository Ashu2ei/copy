import hashlib
current_hw_id = 'COD77BBE0ACE'
license_str = f"{current_hw_id}|FLIPKART10MIN"
test_key = hashlib.sha256(license_str.encode()).hexdigest()[:16].upper()
print(test_key)


current_hw_id2 = 'COD77BBE0ACE'
license_str2 = f"{current_hw_id}|FLIPKART10MIN"
test_key2 = hashlib.sha256(license_str.encode()).hexdigest()[:16].upper()
print(test_key2)