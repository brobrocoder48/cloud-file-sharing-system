import requests

def test_upload():
    # 1. Single file upload
    print("Testing single file...")
    response = requests.post(
        "http://127.0.0.1:8000/upload",
        files=[("files", ("test1.txt", b"Hello World", "text/plain"))]
    )
    print("Single file status:", response.status_code)
    print("Single file response:", response.text)

    # 2. Multiple file upload
    print("\nTesting multiple files...")
    response = requests.post(
        "http://127.0.0.1:8000/upload",
        files=[
            ("files", ("test1.txt", b"Hello 1", "text/plain")),
            ("files", ("test2.txt", b"Hello 2", "text/plain"))
        ]
    )
    print("Multiple files status:", response.status_code)
    print("Multiple files response:", response.text)

if __name__ == "__main__":
    test_upload()
