import sqlite3
from Crypto.Cipher import AES

KEY = bytearray(b'\x93n\x12\xcbC\xe0|\xd0\xa6%7(?KW\xa9\xc2\x02\x97\xc6\\\xd6\xd9c\xf4x\xb9\xe2\x89\x88<\x9d')

conn = sqlite3.connect("database.db")
row = conn.execute("SELECT password FROM users WHERE user_id = 101").fetchone()
data = row[0]

nonce = data[:16]
tag = data[16:32]
ciphertext = data[32:]

cipher = AES.new(KEY, AES.MODE_EAX, nonce=nonce)
plaintext = cipher.decrypt_and_verify(ciphertext, tag)

print(plaintext.decode("utf-8"))
