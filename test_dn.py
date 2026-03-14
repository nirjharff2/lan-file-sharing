import requests

filename = 'test.txt'
url = f'http://localhost:5000/download/{filename}'

print(f"📥 Downloading {filename}...")

response = requests.get(url)

if response.status_code == 200:
    # Save downloaded file
    with open(f'downloaded_{filename}', 'wb') as f:
        f.write(response.content)
    print(f"✅ Downloaded successfully: downloaded_{filename}")
else:
    print(f"❌ Download failed: {response.json()}")