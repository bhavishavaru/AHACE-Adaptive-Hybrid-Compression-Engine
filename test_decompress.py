import requests

filename = "test.png"
img_data = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + b"A"*100
print("Original size:", len(img_data))

# Compress
res1 = requests.post(
    "http://127.0.0.1:8000/api/v1/compress",
    files={"file": (filename, img_data, "image/png")},
    data={"output": "json"}
)
print("Compress status:", res1.status_code)
j = res1.json()
run_id = j.get("run_id")
print("Run ID:", run_id)

# Decompress Download Run
res2 = requests.get(f"http://127.0.0.1:8000/api/v1/download/{run_id}")
print("Archive size:", len(res2.content))

res3 = requests.get(f"http://127.0.0.1:8000/api/v1/decompress-download/{run_id}")
print("Decompressed size:", len(res3.content))
print("Bytes match:", res3.content == img_data)
if not res3.content == img_data:
    print("Mismatched bytes front:", res3.content[:20])

# Direct Decompress Download POST
res4 = requests.post(
    "http://127.0.0.1:8000/api/v1/decompress-download",
    files={"file": res2.content}
)
print("POST Decompress size:", len(res4.content))
print("POST Bytes match:", res4.content == img_data)
