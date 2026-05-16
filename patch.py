import sys, re

path = r'e:\data_compression\backend\engine\operations\advanced_compress.py'
with open(path, 'r', encoding='utf-8') as f:
    code = f.read()

rle_old = r"def custom_rle_compress.*?return bytes\(res\)"
rle_new = r"""def custom_rle_compress(chunk: bytes):
    if not chunk: return b""
    res = bytearray()
    i = 0
    n = len(chunk)
    while i < n:
        run_len = 1
        while i + run_len < n and chunk[i + run_len] == chunk[i] and run_len < 129:
            run_len += 1
        if run_len >= 3:
            res.append(128 + run_len - 2)
            res.append(chunk[i])
            i += run_len
        else:
            lit_len = 0
            while i + lit_len < n and lit_len < 128:
                if i + lit_len + 2 < n and chunk[i + lit_len] == chunk[i + lit_len + 1] == chunk[i + lit_len + 2]:
                    break
                lit_len += 1
            res.append(lit_len - 1)
            res.extend(chunk[i:i+lit_len])
            i += lit_len
    return bytes(res)"""

rle_decomp_old = r"def custom_rle_decompress.*?return bytes\(res\)"
rle_decomp_new = r"""def custom_rle_decompress(chunk: bytes):
    if not chunk: return b""
    res = bytearray()
    i = 0
    n = len(chunk)
    while i < n:
        header = chunk[i]
        i += 1
        if header < 128:
            lit_len = header + 1
            res.extend(chunk[i:i+lit_len])
            i += lit_len
        else:
            run_len = header - 128 + 2
            res.extend([chunk[i]] * run_len)
            i += 1
    return bytes(res)"""

code = re.sub(rle_old, rle_new, code, flags=re.DOTALL)
code = re.sub(rle_decomp_old, rle_decomp_new, code, flags=re.DOTALL)

replacements = [
    ('{"level": 10 if zstd else 9}', '{"level": 19 if zstd else 9}'),
    ('{"quality": 6 if objective=="speed" else 9}', '{"quality": 4 if objective=="speed" else 11}'),
    ('"lzma", {"preset": 6}', '"lzma", {"preset": 9}'),
    ('"brotli", {"quality": 9}', '"brotli", {"quality": 11}'),
    ('{"level": 19} if zstd else {"preset": 6}', '{"level": 22} if zstd else {"preset": 9}')
]

for o, n in replacements:
    code = code.replace(o, n)

with open(path, 'w', encoding='utf-8') as f:
    f.write(code)

print('Success')
