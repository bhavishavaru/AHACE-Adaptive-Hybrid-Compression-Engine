import urllib.request, urllib.parse, json

img_data = b'\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDAT\x08\xd7c\x60\x00\x00\x00\x02\x00\x01\xe2!\xbc3\x00\x00\x00\x00IEND\xaeB\x60\x82'

boundary = '----WebKitFormBoundary7MA4YWxkTrZu0gW'
body = b'--' + boundary.encode() + b'\r\n' + \
       b'Content-Disposition: form-data; name="objective"\r\n\r\n' + b'balanced\r\n' + \
       b'--' + boundary.encode() + b'\r\n' + \
       b'Content-Disposition: form-data; name="output"\r\n\r\n' + b'json\r\n' + \
       b'--' + boundary.encode() + b'\r\n' + \
       b'Content-Disposition: form-data; name="file"; filename="test.png"\r\n' + \
       b'Content-Type: image/png\r\n\r\n' + img_data + b'\r\n' + \
       b'--' + boundary.encode() + b'--\r\n'

req = urllib.request.Request('http://127.0.0.1:8000/api/v1/compress',
                             data=body,
                             headers={'Content-Type': f'multipart/form-data; boundary={boundary}'})

res = urllib.request.urlopen(req)
jd = json.loads(res.read().decode())
run_id = jd.get('run_id')
print("Run ID:", run_id)

req2 = urllib.request.Request(f'http://127.0.0.1:8000/api/v1/decompress-download/{run_id}')
res2 = urllib.request.urlopen(req2)
dec_data = res2.read()

print(f"Match: {img_data == dec_data}")
if img_data != dec_data:
    print(len(img_data), len(dec_data))
