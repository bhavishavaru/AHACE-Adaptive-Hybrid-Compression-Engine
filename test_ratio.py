import urllib.request
import urllib.parse
import json

img_data = b"A" * 150

boundary = '----W'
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

try:
    res = urllib.request.urlopen(req)
    jd = json.loads(res.read().decode())
    print("Ratio:", jd.get('ratio'))
    print("Archive size:", jd.get('archive_size_bytes'))
    print("Original size:", len(img_data))
    print("Codec:", jd.get('codec'))
    print("Status:", jd.get('status_message'))
except Exception as e:
    print(e)
