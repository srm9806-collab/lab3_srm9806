import matplotlib.pyplot as plt
import matplotlib.animation as animation
import time
import math
import socket
import os
import base64
import hashlib
from Crypto.Cipher import AES

SHARED_SECRET = os.getenv("INCUBATOR_SHARED_SECRET", "incubator-lab-secret")
DEFAULT_PASSWORD = os.getenv("INCUBATOR_AUTH_PASSWORD", "")


def _build_key():
    return hashlib.sha256(SHARED_SECRET.encode("utf-8")).digest()


def encrypt_message(message):
    key = _build_key()
    cipher = AES.new(key, AES.MODE_EAX)
    ciphertext, tag = cipher.encrypt_and_digest(message.encode("utf-8"))
    return base64.b64encode(cipher.nonce + tag + ciphertext)


def decrypt_message(payload):
    raw = base64.b64decode(payload)
    nonce = raw[:16]
    tag = raw[16:32]
    ciphertext = raw[32:]
    cipher = AES.new(_build_key(), AES.MODE_EAX, nonce=nonce)
    msg = cipher.decrypt_and_verify(ciphertext, tag)
    return msg.decode("utf-8")


class SimpleNetworkClient:
    def __init__(self, port1, port2):
        now = time.time()
        self.lastTime = now
        self.times = [time.strftime("%H:%M:%S", time.localtime(now-i)) for i in range(30, 0, -1)]
        self.infTemps = [0] * 30
        self.incTemps = [0] * 30
        self.infPort = port1
        self.incPort = port2
        self.infToken = None
        self.incToken = None

    def _send_command(self, port, message):
        s = socket.socket(family=socket.AF_INET, type=socket.SOCK_DGRAM)
        s.sendto(encrypt_message(message), ("127.0.0.1", port))
        msg, addr = s.recvfrom(2048)
        return decrypt_message(msg).strip()

    def updateTime(self):
        now = time.time()
        if math.floor(now) > math.floor(self.lastTime):
            t = time.strftime("%H:%M:%S", time.localtime(now))
            self.times.append(t)
            self.times = self.times[-30:]
            self.lastTime = now

    def getTemperatureFromPort(self, p, tok):
        message = "TOKEN %s GET_TEMP" % tok
        response = self._send_command(p, message)
        return float(response)

    def authenticate(self, p, pw):
        if isinstance(pw, bytes):
            pw = pw.decode("utf-8")
        return self._send_command(p, "AUTH %s" % pw).encode("utf-8")

    def logout(self, p, tok):
        self._send_command(p, "LOGOUT %s" % tok)
        return True

    def setTemperatureC(self, p, tok):
        try:
            self._send_command(p, "TOKEN %s SET_DEGC" % tok)
        except Exception:
            return False
        return True

    def setTemperatureF(self, p, tok):
        try:
            self._send_command(p, "TOKEN %s SET_DEGF" % tok)
        except Exception:
            return False
        return True

    def setTemperatureK(self, p, tok):
        try:
            self._send_command(p, "TOKEN %s SET_DEGK" % tok)
        except Exception:
            return False
        return True

    def updateInfTemp(self, p, tok):
        self.updateTime()
        if self.infToken is None and DEFAULT_PASSWORD:
            self.infToken = self.authenticate(self.infPort, DEFAULT_PASSWORD)
        self.infTemps.append(self.getTemperatureFromPort(p, tok) - 273)
        self.infTemps = self.infTemps[-30:]
        self.infLn.set_data(range(30), self.infTemps)
        return self.infLn,

    def updateIncTemp(self, p, tok):
        self.updateTime()
        if self.incToken is None and DEFAULT_PASSWORD:
            self.incToken = self.authenticate(self.incPort, DEFAULT_PASSWORD)
        self.incTemps.append(self.getTemperatureFromPort(p, tok) - 273)
        self.incTemps = self.incTemps[-30:]
        self.incLn.set_data(range(30), self.incTemps)
        return self.incLn,
