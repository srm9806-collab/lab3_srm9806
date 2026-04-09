# Coding Task 1 Writeup

## SQL Injection

The SQL injection is in the `/login` route in `app.py`. In the failure path, the code builds a query like this:

```python
db_query = "SELECT * FROM users WHERE password = '" + password + "'"
```

Because the input is concatenated directly into the query, I was able to execute:

```text
' OR 1=1 --
```

When that payload is submitted, the query becomes true for the first row and the application returns database content back in the error message.

## Screenshot
I captured the successful SQL injection separately and saved it as:

```text
writeup/screenshot/sql_injection_success.png
```

## Plaintext Password

After pulling the encrypted password blob from the database and decrypting it with the same key used by the application, the plaintext password is:

```text
SQLi_is_easier_than_this
```

## decrypt.py

The file `decrypt.py` is included in the submission. It opens `database.db`, reads the stored password, and decrypts it using the same AES-EAX values used by the web application.

## New Vulnerabilities Found


### 1. Sensitive error disclosure in `app.py`
When login fails, the application tries to query the database again and then returns raw row values or an exception message to the user. That leaks information that should stay on the server side.

**Why it matters:**  
It gives an attacker direct feedback and may reveal tokens, password info, or internal errors.

**Suggested fix:**  
Return a generic message like `Invalid credentials` and keep detailed errors only in server logs.

### 2. Reversible password storage
The password in the database is encrypted with AES instead of being stored as a one-way salted hash. Because the AES key is hardcoded in the source, anyone with code access can decrypt it.

**Why it matters:**  
This means the stored password is recoverable, which defeats the point of password protection.

**Suggested fix:**  
Store passwords with a salted password hash such as bcrypt or PBKDF2 instead of reversible encryption.

### 3. Fixed AES nonce in `app.py`
The password encryption function uses the same nonce every time:

```python
nonce = b'0123456789abcdef'
```

**Why it matters:**  
Reusing a nonce is a bad cryptographic practice and makes the output deterministic for the same plaintext.

**Suggested fix:**  
Use a fresh random nonce each time if encryption is needed. In this case, hashing would be better than encryption.

### 4. No real session enforcement in the web app
The original Flask routes trust whatever token comes back in the form. The browser effectively tells the server what token to use.

**Why it matters:**  
If a token is stolen, replayed, or guessed, the attacker can call the temperature routes directly.

**Suggested fix:**  
Store the token in a real Flask session and compare requests against the server-side session value.

### 5. Shared mutable state for degree units
The server stores the temperature unit (`F`, `C`, or `K`) in one shared variable for the whole service.

**Why it matters:**  
One client can change the display unit for everyone else, which is not good in a medical setting.

**Suggested fix:**  
Track degree-unit preference per client or avoid making it global state.

### 6. `run()` / `processCommands()` issue
This is the one the assignment specifically asked for. In the original server, `run()` partially validates a message and then hands the rest off to `processCommands()`, which splits on semicolons and continues processing. That is too permissive.

**Why it matters:**  
A parser that accepts too many shapes of input tends to create weird edge cases, command smuggling, or security bypasses.

**Suggested fix:**  
Only accept one command format at a time. Parse the entire request in one place, use strict token positions, and reject anything extra.

## General Comment

A lot of the security problems in this project come from the same pattern: the code trusts user-controlled input too early. Once I started following that pattern through the files, the vulnerabilities became much easier to spot.
