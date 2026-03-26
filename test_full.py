import subprocess
import time
import requests

def run_test():
    # Start server
    proc = subprocess.Popen(["python", "-m", "uvicorn", "src.server:app", "--port", "8001"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    time.sleep(2)
    
    try:
        # Test 1 file
        print("Testing single file via live server...")
        res1 = requests.post("http://127.0.0.1:8001/upload", files=[("files", ("test1.txt", b"Hello", "text/plain"))])
        print("Res1:", res1.status_code, res1.text)

        # Test multiple files
        print("Testing multiple files via live server...")
        res2 = requests.post("http://127.0.0.1:8001/upload", files=[("files", ("test1.txt", b"Hello", "text/plain")), ("files", ("test2.txt", b"World", "text/plain"))])
        print("Res2:", res2.status_code, res2.text)
    except Exception as e:
        print("Exception:", e)
    finally:
        proc.terminate()
        out, _ = proc.communicate()
        print("\n--- SERVER LOG ---")
        print(out)

if __name__ == "__main__":
    run_test()
