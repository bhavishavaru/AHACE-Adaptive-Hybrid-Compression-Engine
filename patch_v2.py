import sys, re

path = r'e:\data_compression\backend\engine\operations\advanced_compress.py'
with open(path, 'r', encoding='utf-8') as f:
    code = f.read()

# I need to insert custom_rle_old_decompress
old_decomp = """def custom_rle_old_decompress(chunk: bytes):
    if not chunk: return b""
    res = bytearray()
    for i in range(0, len(chunk), 2):
        if i+1 < len(chunk):
            count = chunk[i]
            val = chunk[i+1]
            res.extend([val]*count)
    return bytes(res)

"""

if 'def custom_rle_old_decompress' not in code:
    code = code.replace('def custom_rle_compress', old_decomp + 'def custom_rle_compress')

code = code.replace('codec = "custom_rle"', 'codec = "custom_rle_v2"')
code = code.replace('elif codec == "custom_rle": return idx, custom_rle_compress(chunk)', 'elif codec == "custom_rle_v2": return idx, custom_rle_compress(chunk)')

code = code.replace('elif codec == "custom_rle": return i, custom_rle_decompress(chunk)', 'elif codec == "custom_rle": return i, custom_rle_old_decompress(chunk)\n        elif codec == "custom_rle_v2": return i, custom_rle_decompress(chunk)')

with open(path, 'w', encoding='utf-8') as f:
    f.write(code)

print('Patched successfully')
