import os
import sys
import json
import uuid
import base64
import socket
import zipfile
import io
import asyncio
import time
from typing import List
from contextlib import asynccontextmanager
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import Response, FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

# Ensure the src directory is in path for sibling imports
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SRC_DIR)
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from crypto_utils import (
    generate_rsa_key_pair, generate_aes_key, encrypt_file_data, 
    decrypt_file_data, encrypt_aes_key_with_rsa, decrypt_aes_key_with_rsa
)

# --- Public tunnel via localhost.run (no account required) ---
PUBLIC_URL = None
_tunnel_proc = None

import subprocess, threading, re

def _start_tunnel():
    """Opens an SSH reverse tunnel to localhost.run in a background thread."""
    global PUBLIC_URL, _tunnel_proc
    try:
        _tunnel_proc = subprocess.Popen(
            ["ssh", "-o", "StrictHostKeyChecking=no",
             "-o", "ServerAliveInterval=30",
             "-R", "80:127.0.0.1:8000",
             "localhost.run"],  # Uses your registered SSH key for a persistent subdomain
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True
        )
        for line in _tunnel_proc.stdout:
            print("[tunnel]", line, end="")
            # localhost.run prints the public URL like: https://abc123.lhr.life
            match = re.search(r"https://[a-z0-9\-]+\.lhr\.life", line)
            if match and PUBLIC_URL is None:
                PUBLIC_URL = match.group(0)
                print(f"\n🌐 Public URL (works from anywhere): {PUBLIC_URL}\n")
    except Exception as e:
        print(f"⚠️  Tunnel failed to start: {e}")

async def cleanup_old_files():
    while True:
        try:
            await asyncio.sleep(60 * 5)  # Check every 5 minutes
            
            async with metadata_lock:
                metadata = load_metadata()
                
            current_time = time.time()
            deleted_any = False
            
            # Using list(metadata.keys()) so we can pop items while iterating
            for file_id in list(metadata.keys()):
                file_info = metadata[file_id]
                file_path = os.path.join(STORAGE_DIR, file_id + ".enc")
                
                # Fetch upload_time, fallback to file modified time, then fallback to current_time
                upload_time = file_info.get("upload_time")
                if upload_time is None:
                    if os.path.exists(file_path):
                        upload_time = os.path.getmtime(file_path)
                    else:
                        upload_time = current_time
                
                # If older than 1 hour (3600 seconds)
                if current_time - upload_time > 3600:
                    if os.path.exists(file_path):
                        os.remove(file_path)
                    
                    del metadata[file_id]
                    deleted_any = True
                    print(f"[cleanup] Auto-deleted expired file: {file_id}")
            
            if deleted_any:
                async with metadata_lock:
                    save_metadata(metadata)
        
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"[cleanup] Error: {e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    t = threading.Thread(target=_start_tunnel, daemon=True)
    t.start()
    
    # Start cleanup task
    cleanup_task = asyncio.create_task(cleanup_old_files())
    
    yield
    
    # Cancel cleanup task
    cleanup_task.cancel()
    
    if _tunnel_proc:
        _tunnel_proc.terminate()

app = FastAPI(title="Secure File Sharing API", lifespan=lifespan)


STORAGE_DIR = os.path.join(ROOT_DIR, "storage")
METADATA_FILE = os.path.join(STORAGE_DIR, "metadata.json")
STATIC_DIR = os.path.join(ROOT_DIR, "static")

# In a real system, RSA keys would be managed securely or provided by the client.
# For this demo, we auto-generate a master key pair on startup if it doesn't exist.
MASTER_KEY_DIR = os.path.join(STORAGE_DIR, "keys")
PRIVATE_KEY_PATH = os.path.join(MASTER_KEY_DIR, "master_private.pem")
PUBLIC_KEY_PATH = os.path.join(MASTER_KEY_DIR, "master_public.pem")

os.makedirs(STORAGE_DIR, exist_ok=True)
os.makedirs(MASTER_KEY_DIR, exist_ok=True)

def load_or_create_master_keys():
    if os.path.exists(PRIVATE_KEY_PATH) and os.path.exists(PUBLIC_KEY_PATH):
        with open(PRIVATE_KEY_PATH, "rb") as f:
            private_pem = f.read()
        with open(PUBLIC_KEY_PATH, "rb") as f:
            public_pem = f.read()
    else:
        private_pem, public_pem = generate_rsa_key_pair()
        with open(PRIVATE_KEY_PATH, "wb") as f:
            f.write(private_pem)
        with open(PUBLIC_KEY_PATH, "wb") as f:
            f.write(public_pem)
    return private_pem, public_pem

MASTER_PRIVATE_PEM, MASTER_PUBLIC_PEM = load_or_create_master_keys()

def get_local_ip():
    """Returns the machine's LAN IP address."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def load_metadata():
    if os.path.exists(METADATA_FILE):
        with open(METADATA_FILE, "r") as f:
            return json.load(f)
    return {}

def save_metadata(metadata):
    with open(METADATA_FILE, "w") as f:
        json.dump(metadata, f, indent=4)

metadata_lock = asyncio.Lock()

os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/server-info")
async def server_info():
    return {
        "ip": get_local_ip(),
        "port": 8000,
        "public_url": PUBLIC_URL  # Will be the ngrok HTTPS URL if tunnel is active
    }

@app.get("/")
async def serve_frontend():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))

@app.post("/upload")
async def upload_file(files: List[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
        
    if len(files) == 1:
        file = files[0]
        file_bytes = await file.read()
        filename = file.filename
        content_type = file.content_type
    else:
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
            for i, f in enumerate(files):
                f_bytes = await f.read()
                fname = f.filename if f.filename else f"file_{i+1}"
                zip_file.writestr(fname, f_bytes)
        file_bytes = zip_buffer.getvalue()
        filename = "archive.zip"
        content_type = "application/zip"

    # Generate random AES Key
    aes_key = generate_aes_key()
    
    # Encrypt file with AES
    ciphertext, iv = encrypt_file_data(file_bytes, aes_key)
    
    # Encrypt AES Key with Master RSA Public Key
    encrypted_aes_key = encrypt_aes_key_with_rsa(aes_key, MASTER_PUBLIC_PEM)
    
    # Generate unique ID for the file
    file_id = str(uuid.uuid4())
    file_path = os.path.join(STORAGE_DIR, file_id + ".enc")
    
    # Save encrypted file
    with open(file_path, "wb") as f_out:
        f_out.write(ciphertext)
        
    # Save metadata
    async with metadata_lock:
        metadata = load_metadata()
        metadata[file_id] = {
            "filename": filename,
            "iv": base64.b64encode(iv).decode('utf-8'),
            "encrypted_aes_key": base64.b64encode(encrypted_aes_key).decode('utf-8'),
            "content_type": content_type,
            "upload_time": time.time()
        }
        save_metadata(metadata)
    
    return {"message": "File(s) uploaded and encrypted successfully", "file_id": file_id}

@app.get("/download/{file_id}")
async def download_file(file_id: str):
    metadata = load_metadata()
    if file_id not in metadata:
        raise HTTPException(status_code=404, detail="File not found")
        
    file_info = metadata[file_id]
    file_path = os.path.join(STORAGE_DIR, file_id + ".enc")
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Encrypted file missing from storage")
        
    # Load metadata components
    iv = base64.b64decode(file_info["iv"])
    encrypted_aes_key = base64.b64decode(file_info["encrypted_aes_key"])
    
    # Read encrypted file
    with open(file_path, "rb") as f:
        ciphertext = f.read()
        
    # Decrypt AES Key using Master RSA Private Key
    try:
        aes_key = decrypt_aes_key_with_rsa(encrypted_aes_key, MASTER_PRIVATE_PEM)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to decrypt AES key: {str(e)}")
        
    # Decrypt file data using AES Key
    try:
        decrypted_data = decrypt_file_data(ciphertext, aes_key, iv)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to decrypt file data: {str(e)}")
        
    return Response(
        content=decrypted_data, 
        media_type=file_info.get("content_type", "application/octet-stream"),
        headers={
            "Content-Disposition": f'attachment; filename="{file_info["filename"]}"'
        }
    )

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
