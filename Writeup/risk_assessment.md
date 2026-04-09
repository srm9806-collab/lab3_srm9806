# Risk Assessment

## Risk Table


| Threat No. | Brief Description | Likelihood | Impact | Risk | Do You Agree? |
|---|---|---|---|---|---|
| 1 | Plaintext network traffic exposes passwords and tokens | High | High | High | Yes |
| 2 | Hardcoded password in the network code | High | High | High | Yes |
| 3 | Token list can grow without a limit and cause a denial of service | High | Medium | High | Yes |
| 4 | SQL injection in the login page leaks database contents | High | High | High | Yes |
| 5 | Password storage is reversible because the AES key is hardcoded | Medium | High | High | Yes |
| 6 | Flask routes trust a token coming from the browser with no real session check | High | High | High | Yes |
| 7 | Temperature display unit is shared globally, so one user can affect another | Medium | Medium | Medium | Yes |
| 8 | The split between `run()` and `processCommands()` makes command handling too loose | Medium | High | High | Yes |

## Justifications

### Threat 1 – Plaintext network traffic exposes passwords and tokens
**Likelihood: High**  
In the original code, the client sends `AUTH`, tokens, and commands over UDP as normal strings. Anyone who can watch the traffic can read them directly.

**Impact: High**  
If someone gets a valid password or token, they can issue commands and read temperatures. In a medical device, that is a serious problem because incorrect control or monitoring could affect infant safety.

**Risk Level: High**  
I agree with the high rating because it is easy to exploit and the impact is severe.

**Assumptions:**  
The attacker can observe or inject traffic on the same local network or on the host running the simulator.

### Threat 2 – Hardcoded password in the network code
**Likelihood: High**  
The original password is written directly in both the client and server code. Anyone who sees the code, screenshots, or logs can recover it.

**Impact: High**  
Once the password is known, the attacker can authenticate and create valid session tokens.

**Risk Level: High**  
I agree with the rating. This is one of the easiest issues to exploit in the codebase.

**Assumptions:**  
The attacker has access to the repository, a copied file, or any environment where the code is visible.

### Threat 3 – Token list can grow without a limit
**Likelihood: High**  
Every successful `AUTH` request creates a new token and the old implementation keeps all of them in a list forever unless they are manually logged out.

**Impact: Medium**  
The result is mainly a denial of service. The service could slow down or crash, which means remote monitoring would stop working.

**Risk Level: High**  
I agree with the rating because it is easy to trigger even though the impact is more about availability than direct compromise.

**Assumptions:**  
The attacker can send repeated authentication requests.

### Threat 4 – SQL injection in the login page
**Likelihood: High**  
The login route builds a SQL query using string concatenation in the error path. That makes it straightforward to inject something like `' OR 1=1 --`.

**Impact: High**  
The query can leak the contents of the first row, including the encrypted password blob and the action token stored in the database.

**Risk Level: High**  
I agree with this rating. The attack is simple and gives away sensitive values.

**Assumptions:**  
The attacker can reach the Flask login page.

### Threat 5 – Password storage is reversible
**Likelihood: Medium**  
This one is a little less direct because the attacker needs access to the code or application files, but the AES key is hardcoded in `app.py` so the stored password can be decrypted.

**Impact: High**  
The attacker can recover the real plaintext password and reuse it.

**Risk Level: High**  
I still agree with the high rating because once the code is exposed, the stored password is no longer protected in any meaningful way.

**Assumptions:**  
The attacker can access the application source or host files.

### Threat 6 – Flask routes trust the browser token
**Likelihood: High**  
The `/get_temp` and `/set_temp_*` routes accept an `authToken` from the form and use it directly. There is no strong server-side session check in the original code.

**Impact: High**  
If an attacker gets a token, they can use the same routes to interact with the system.

**Risk Level: High**  
I agree because it makes the web side depend too much on client-supplied data.

**Assumptions:**  
The attacker can submit requests to the Flask app.

### Threat 7 – Global temperature unit setting
**Likelihood: Medium**  
The server stores the degree unit in one shared variable. If one person changes it to C, F, or K, that setting affects other users too.

**Impact: Medium**  
This is not as severe as a full compromise, but it can confuse medical staff and make temperature readings harder to interpret.

**Risk Level: Medium**  
I agree with the medium rating. It is a real integrity/usability problem but not the worst issue in the system.

**Assumptions:**  
Multiple users are connected to the same service.

### Threat 8 – `run()` / `processCommands()` command-handling issue
**Likelihood: Medium**  
In the original code, `run()` checks part of the input and then passes the rest of the string into `processCommands()`, which splits on semicolons and keeps going. That makes the parser looser than it should be.

**Impact: High**  
A loose parser is dangerous because it opens the door to unintended commands, token abuse, and more ways to stress or confuse the server.

**Risk Level: High**  
I agree with this rating because the parsing logic is part of the security boundary and should be strict.

**Assumptions:**  
The attacker can send specially crafted packets to the server.


