import requests

filename = "test.png"
# minimal PNG data
img_data = b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDAT\x08\xd7c\x60\x00\x00\x00\x02\x00\x01\xe2!\xbc3\x00\x00\x00\x00IEND\xaeB\x60\x82"

res1 = requests.post(
    "http://127.0.0.1:8000/api/v1/compress",
    files={"file": (filename, img_data, "image/png")},
    data={"output": "json"}
)
try:
    j = res1.json()
    run_id = j["run_id"]
    print(f"Run ID: {run_id}")

    res2 = requests.get(f"http://127.0.0.1:8000/api/v1/decompress-download/{run_id}")
    d_data = res2.content
    print("Match:", d_data == img_data)
    if d_data != img_data:
        print("Original len:", len(img_data), "Download len:", len(d_data))
        print("Diff:", d_data)
except Exception as e:
    print(e)
