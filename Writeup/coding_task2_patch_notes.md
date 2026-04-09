# Coding Task 2 Patch Notes


## 1. Hardcoded Password

### Original problem
The network password was hardcoded in both `SampleNetworkServer.py` and `SampleNetworkClient.py` as:

```text
!Q#E%T&U8i6y4r2w
```

That meant anyone who had the code could immediately recover it.

### What I changed
I removed the hardcoded password from both files.

- In the server, the authentication password is now loaded from `INCUBATOR_AUTH_PASSWORD`.
- In the client, the default password is also loaded from `INCUBATOR_AUTH_PASSWORD` instead of being embedded in the source.

### Why this is better
The secret is no longer stored directly in the codebase. In a real deployment, environment variables or a secret manager would be the safer place for it.

---

## 2. Token List Growth

### Original problem
The server stored tokens in a plain list with no expiration and no maximum size. A client could keep authenticating and force the list to grow until the service slowed down or crashed.

### What I changed
I replaced the list with a dictionary that stores token expiration times.

I also added:
- `MAX_TOKENS = 100`
- `TOKEN_EXPIRY_SECONDS = 1800`
- a `purgeExpiredTokens()` helper
- token refresh on valid use
- rejection of new sessions once the limit is reached

### Why this is better
This keeps the token store from growing forever and directly addresses the denial-of-service issue the assignment called out.

---

## 3. Plaintext Authentication and Plaintext Tokens

### Original problem
The old client and server sent passwords, tokens, and commands over UDP as readable strings.

### What I changed
I added encrypted message handling to both the client and server using AES-EAX with a shared key derived from `INCUBATOR_SHARED_SECRET`.

- The client now encrypts outbound commands before sending them.
- The server decrypts inbound commands before parsing them.
- The server encrypts responses before sending them back.
- The client decrypts responses before using them.

### Why this is better
The values are no longer exposed directly.
---

## 4. Parser Cleanup Related to `run()` / `processCommands()`

### Original problem
The original code split validation across `run()` and `processCommands()` and also used semicolon splitting, which made the parser loose and harder to reason about.

### What I changed
I simplified the protocol so that the server expects one of these forms:

- `AUTH <password>`
- `LOGOUT <token>`
- `TOKEN <token> <command>`

The server now validates the full message structure in one place and rejects messages that don't align.

### Why this matters
This makes the command handling more predictable and closes off one of the new vulnerabilities I documented in Coding Task 1.

---

## 5. Extra Web-App Cleanup

 I also updated `app.py` because it had a couple of obvious issues.

### Changes made
- removed the SQL-injection-prone debug query
- stopped returning raw database values in errors
- added a simple Flask session check so the form token has to match the server-side session token

### Why I included this
Since the web app is part of the project, it felt incomplete to leave it untouched when the bugs were visible.

## Files Changed

- `SampleNetworkServer.py`
- `SampleNetworkClient.py`
- `app.py`

