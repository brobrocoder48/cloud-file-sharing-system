import os
import shutil

# Ensure clean storage for tests before importing server
if os.path.exists("storage"):
    shutil.rmtree("storage")

from fastapi.testclient import TestClient
from server import app

client = TestClient(app)

def test_upload_download():
    print("Testing File Upload...")
    test_filename = "test_doc.txt"
    test_content = b"This is a highly classified document. Do not share with anyone."
    
    response = client.post(
        "/upload",
        files=[("files", (test_filename, test_content, "text/plain"))]
    )
    assert response.status_code == 200, f"Upload failed: {response.text}"
    data = response.json()
    assert "file_id" in data
    file_id = data["file_id"]
    print(f"✓ Upload successful. Encrypted File ID: {file_id}")
    
    print("Testing File Download...")
    response = client.get(f"/download/{file_id}")
    assert response.status_code == 200, f"Download failed: {response.text}"
    assert response.content == test_content, "Decrypted content does not match original!"
    print("✓ Download and decryption successful.")

if __name__ == "__main__":
    test_upload_download()
    print("\nAll API tests passed successfully!")
