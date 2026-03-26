import httpx
import sys

# Get current public url
try:
    info = httpx.get("http://127.0.0.1:8000/server-info").json()
    public_url = info.get("public_url")
    if not public_url:
        print("No public URL active!")
        sys.exit(1)
except Exception as e:
    print("Failed to get public_url:", e)
    sys.exit(1)

base_url = "http://127.0.0.1:8000"

print(f"Testing upload via {base_url} ...")
files = {'file': ('tunnel_test.txt', b'Hello Secret through the tunnel')}
resp = httpx.post(f"{base_url}/upload", files=files)
print("Upload Status:", resp.status_code)
file_id = resp.json()['file_id']
print("File ID:", file_id)

print(f"Testing download via {public_url} ...")
dl_url = f"{public_url}/download/{file_id}"
dl_resp = httpx.get(dl_url, follow_redirects=True)
print("Download Status:", dl_resp.status_code)
if dl_resp.status_code == 200:
    print("Content:", dl_resp.content)
else:
    print("Error:", dl_resp.text)
