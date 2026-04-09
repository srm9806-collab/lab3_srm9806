from flask import render_template, Flask, request, redirect, session
import os
import infinc
import SampleNetworkClient
import sqlite3
from Crypto.Cipher import AES

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "lab3-dev-secret")


def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn


def encrypt_password(password):
    key = bytearray(b'\x93n\x12\xcbC\xe0|\xd0\xa6%7(?KW\xa9\xc2\x02\x97\xc6\\\xd6\xd9c\xf4x\xb9\xe2\x89\x88<\x9d')
    nonce = b'0123456789abcdef'
    cipher = AES.new(key, AES.MODE_EAX, nonce=nonce)
    ciphertext, tag = cipher.encrypt_and_digest(password.encode())
    return cipher.nonce + tag + ciphertext


def verify_password(conn, user_password):
    db_query = "SELECT * FROM users WHERE user_id = ?"
    db_result = conn.execute(db_query, (101,)).fetchone()
    if db_result is None:
        return False, ''
    db_password = db_result["password"]
    encrypted_password = encrypt_password(user_password)
    if encrypted_password == db_password:
        act_token = db_result["act_token"]
        return True, act_token
    return False, ''


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html')

    conn = get_db_connection()
    password = request.form.get('authToken', '')
    is_password, act_token = verify_password(conn, password)

    if is_password:
        snc = SampleNetworkClient.SimpleNetworkClient(23456, 23457)
        is_auth = snc.authenticate(23456, bytes(act_token, 'utf-8'))
        token = is_auth.decode('utf-8')
        session["auth_token"] = token
        return render_template('authenticate.html', Temp="0.00", Token=token)

    return render_template('login.html', Err="Invalid credentials")


def get_session_token(form_token):
    session_token = session.get("auth_token")
    if session_token and form_token == session_token:
        return session_token
    return None


@app.route('/get_temp', methods=['POST'])
def start_infinc():
    auth_token = get_session_token(request.form.get('authToken'))
    if auth_token is None:
        return render_template('login.html', Err="Please log in again")

    snc = SampleNetworkClient.SimpleNetworkClient(23456, 23457)
    try:
        temp = snc.getTemperatureFromPort(23456, auth_token)
    except Exception:
        temp = "Bad Token"
    return render_template('authenticate.html', Token=auth_token, Temp=temp)


@app.route('/set_temp_c', methods=['POST'])
def set_temp_c():
    auth_token = get_session_token(request.form.get('authToken'))
    if auth_token is None:
        return render_template('login.html', Err="Please log in again")

    snc = SampleNetworkClient.SimpleNetworkClient(23456, 23457)
    try:
        snc.setTemperatureC(23456, auth_token)
        temp = snc.getTemperatureFromPort(23456, auth_token)
    except Exception:
        temp = "Bad Token"
    return render_template('authenticate.html', Token=auth_token, Temp=temp)


@app.route('/set_temp_f', methods=['POST'])
def set_temp_f():
    auth_token = get_session_token(request.form.get('authToken'))
    if auth_token is None:
        return render_template('login.html', Err="Please log in again")

    snc = SampleNetworkClient.SimpleNetworkClient(23456, 23457)
    try:
        snc.setTemperatureF(23456, auth_token)
        temp = snc.getTemperatureFromPort(23456, auth_token)
    except Exception:
        temp = "Bad Token"
    return render_template('authenticate.html', Token=auth_token, Temp=temp)


@app.route('/set_temp_k', methods=['POST'])
def set_temp_k():
    auth_token = get_session_token(request.form.get('authToken'))
    if auth_token is None:
        return render_template('login.html', Err="Please log in again")

    snc = SampleNetworkClient.SimpleNetworkClient(23456, 23457)
    try:
        snc.setTemperatureK(23456, auth_token)
        temp = snc.getTemperatureFromPort(23456, auth_token)
    except Exception:
        temp = "Bad Token"
    return render_template('authenticate.html', Token=auth_token, Temp=temp)
