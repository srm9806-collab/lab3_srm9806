import threading
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import infinc
import time
import math
import socket
import fcntl
import os
import errno
import random
import string
import base64
import hashlib
from Crypto.Cipher import AES

MAX_TOKENS = 100
TOKEN_EXPIRY_SECONDS = 1800
AUTH_PASSWORD = os.getenv("INCUBATOR_AUTH_PASSWORD", "")
SHARED_SECRET = os.getenv("INCUBATOR_SHARED_SECRET", "incubator-lab-secret")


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


class SmartNetworkThermometer(threading.Thread):
    def __init__(self, source, updatePeriod, port):
        threading.Thread.__init__(self, daemon=True)
        self.source = source
        self.updatePeriod = updatePeriod
        self.curTemperature = 0
        self.updateTemperature()
        self.tokens = {}
        self.serverSocket = socket.socket(family=socket.AF_INET, type=socket.SOCK_DGRAM)
        self.serverSocket.bind(("127.0.0.1", port))
        fcntl.fcntl(self.serverSocket, fcntl.F_SETFL, os.O_NONBLOCK)
        self.deg = "K"

    def purgeExpiredTokens(self):
        now = time.time()
        expired = [tok for tok, expires in self.tokens.items() if expires <= now]
        for tok in expired:
            del self.tokens[tok]

    def setSource(self, source):
        self.source = source

    def setUpdatePeriod(self, updatePeriod):
        self.updatePeriod = updatePeriod

    def setDegreeUnit(self, s):
        self.deg = s
        if self.deg not in ["F", "K", "C"]:
            self.deg = "K"

    def updateTemperature(self):
        self.curTemperature = self.source.getTemperature()

    def getTemperature(self):
        if self.deg == "C":
            return self.curTemperature - 273
        if self.deg == "F":
            return (self.curTemperature - 273) * 9 / 5 + 32
        return self.curTemperature

    def sendResponse(self, data, addr):
        if isinstance(data, str):
            data = data.encode("utf-8")
        self.serverSocket.sendto(encrypt_message(data.decode("utf-8") if isinstance(data, bytes) else data), addr)

    def createToken(self):
        self.purgeExpiredTokens()
        if len(self.tokens) >= MAX_TOKENS:
            return None
        token = ''.join(random.choice(string.ascii_uppercase + string.ascii_lowercase + string.digits) for _ in range(16))
        self.tokens[token] = time.time() + TOKEN_EXPIRY_SECONDS
        return token

    def isValidToken(self, token):
        self.purgeExpiredTokens()
        return token in self.tokens

    def handleOpenCommand(self, parts, addr):
        if len(parts) != 2:
            self.sendResponse("Bad Command\n", addr)
            return

        command, value = parts
        if command == "AUTH":
            if not AUTH_PASSWORD:
                self.sendResponse("Server not configured\n", addr)
                return
            if value == AUTH_PASSWORD:
                token = self.createToken()
                if token is None:
                    self.sendResponse("Too Many Sessions\n", addr)
                else:
                    self.sendResponse(token, addr)
            else:
                self.sendResponse("Incorrect password", addr)
        elif command == "LOGOUT":
            if value in self.tokens:
                del self.tokens[value]
            self.sendResponse("OK\n", addr)
        else:
            self.sendResponse("Invalid Command\n", addr)

    def handleProtectedCommand(self, parts, addr):
        # Format is: TOKEN <token> <command>
        if len(parts) != 3 or parts[0] != "TOKEN":
            self.sendResponse("Bad Command\n", addr)
            return

        token = parts[1]
        command = parts[2]

        if not self.isValidToken(token):
            self.sendResponse("Bad Token\n", addr)
            return

        # refresh the token on use
        self.tokens[token] = time.time() + TOKEN_EXPIRY_SECONDS

        if command == "SET_DEGF":
            self.deg = "F"
            self.sendResponse("OK\n", addr)
        elif command == "SET_DEGC":
            self.deg = "C"
            self.sendResponse("OK\n", addr)
        elif command == "SET_DEGK":
            self.deg = "K"
            self.sendResponse("OK\n", addr)
        elif command == "GET_TEMP":
            self.sendResponse("%f\n" % self.getTemperature(), addr)
        elif command == "UPDATE_TEMP":
            self.updateTemperature()
            self.sendResponse("OK\n", addr)
        else:
            self.sendResponse("Invalid Command\n", addr)

    def run(self):
        while True:
            try:
                msg, addr = self.serverSocket.recvfrom(2048)
                try:
                    msg = decrypt_message(msg).strip()
                except Exception:
                    self.serverSocket.sendto(b"Bad Command\n", addr)
                    time.sleep(self.updatePeriod)
                    continue

                parts = msg.split()
                if not parts:
                    self.sendResponse("Bad Command\n", addr)
                elif parts[0] in ["AUTH", "LOGOUT"]:
                    self.handleOpenCommand(parts, addr)
                elif parts[0] == "TOKEN":
                    self.handleProtectedCommand(parts, addr)
                else:
                    self.sendResponse("Authenticate First\n", addr)

            except IOError as e:
                if e.errno != errno.EWOULDBLOCK:
                    pass

            self.purgeExpiredTokens()
            self.updateTemperature()
            time.sleep(self.updatePeriod)


class SimpleClient:
    def __init__(self, therm1, therm2):
        self.fig, self.ax = plt.subplots()
        now = time.time()
        self.lastTime = now
        self.times = [time.strftime("%H:%M:%S", time.localtime(now-i)) for i in range(30, 0, -1)]
        self.infTemps = [0] * 30
        self.incTemps = [0] * 30
        self.infLn, = plt.plot(range(30), self.infTemps, label="Infant Temperature")
        self.incLn, = plt.plot(range(30), self.incTemps, label="Incubator Temperature")
        plt.xticks(range(30), self.times, rotation=45)
        plt.ylim((20, 50))
        plt.legend(handles=[self.infLn, self.incLn])
        self.infTherm = therm1
        self.incTherm = therm2

        self.ani = animation.FuncAnimation(self.fig, self.updateInfTemp, interval=500)
        self.ani2 = animation.FuncAnimation(self.fig, self.updateIncTemp, interval=500)

    def updateTime(self):
        now = time.time()
        if math.floor(now) > math.floor(self.lastTime):
            t = time.strftime("%H:%M:%S", time.localtime(now))
            self.times.append(t)
            self.times = self.times[-30:]
            self.lastTime = now
            plt.xticks(range(30), self.times, rotation=45)
            plt.title(time.strftime("%A, %Y-%m-%d", time.localtime(now)))

    def updateInfTemp(self, frame):
        self.updateTime()
        self.infTemps.append(self.infTherm.getTemperature() - 273)
        self.infTemps = self.infTemps[-30:]
        self.infLn.set_data(range(30), self.infTemps)
        return self.infLn,

    def updateIncTemp(self, frame):
        self.updateTime()
        self.incTemps.append(self.incTherm.getTemperature() - 273)
        self.incTemps = self.incTemps[-30:]
        self.incLn.set_data(range(30), self.incTemps)
        return self.incLn,


UPDATE_PERIOD = .05
SIMULATION_STEP = .1

bob = infinc.Human(mass=8, length=1.68, temperature=36 + 273)
bobThermo = SmartNetworkThermometer(bob, UPDATE_PERIOD, 23456)
bobThermo.start()

inc = infinc.Incubator(width=1, depth=1, height=1, temperature=37 + 273, roomTemperature=20 + 273)
incThermo = SmartNetworkThermometer(inc, UPDATE_PERIOD, 23457)
incThermo.start()

incHeater = infinc.SmartHeater(powerOutput=1500, setTemperature=45 + 273, thermometer=incThermo, updatePeriod=UPDATE_PERIOD)
inc.setHeater(incHeater)
incHeater.start()

sim = infinc.Simulator(infant=bob, incubator=inc, roomTemp=20 + 273, timeStep=SIMULATION_STEP, sleepTime=SIMULATION_STEP / 10)
sim.start()

sc = SimpleClient(bobThermo, incThermo)

plt.grid()
plt.show()
