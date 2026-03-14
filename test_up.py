import requests
import os

# Create a test file if it doesn't exist
test_file = 'test.txt'
if not os.path.exists(test_file):
    with open(test_file, 'w') as f:
        f.write('This is a test file for LAN file sharing system.\n')
        f.write('Upload test successful!\n')

# Upload file
url = 'http://localhost:5000/upload'

print("Uploading file...")
with open(test_file, 'rb') as f:
    files = {'file': f}
    response = requests.post(url, files=files)

print(f"Status Code: {response.status_code}")
print(f"Response: {response.json()}")

if response.status_code == 200:
    print("Upload successful!")
else:
    print("Upload failed!")