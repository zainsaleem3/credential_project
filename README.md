# Academic Credential Verification

Local educational prototype with a single trusted issuer. Python 3.10+ recommended.

## Windows PowerShell setup

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000. Copy the demo issuer password printed in the terminal.

## Demonstration
1. Issue a fictional credential with the issuer password.
2. Save or copy the JSON certificate.
3. Paste the JSON into Verify credential. Expect Valid.
4. Change the degree in the JSON and verify again. Expect Invalid credential or signature.
5. Open Blockchain explorer to see the linked blocks and signatures.
6. Revoke the original credential using its ID and issuer password. Verify the original again: Revoked.

## Testing
```powershell
.\.venv\Scripts\python.exe -m unittest -v
```
Ten core tests were executed successfully during preparation; see test-results.txt. HTTP smoke checks also passed for all five pages, issuance, verification, revocation and rejection of an incorrect issuer password. Run your own tests and capture actual screenshots for the submission.

## Architecture and limitations
SHA-256 links blocks and fingerprints canonical credential JSON. Ed25519 signs credentials and blocks. Random credential identifiers and nonces distinguish records; the chain stores only the credential hash and identifier, not student names or degrees. Revocation is a separate signed event. JSON persists locally. The private key remains on the local machine; do not commit the data directory. This is not a distributed consensus network: it has one issuer, one node, no independent validators or externally anchored checkpoint. A compromised signing key or deletion/rollback of the ledger can undermine trust. The issuer password is a demo control, not production identity management. Use only fictional data and run on localhost with one worker. The institution field is descriptive, not proof of separate institution authorization.

## GitHub
Create a repository, add the project files, and have each member review, implement and commit their actual contributions. Do not commit student data or keys. Submit the real repository URL and explain actual contributions. No repository has been created by this package.

## References
- Python hashlib: https://docs.python.org/3/library/hashlib.html
- Ed25519: https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ed25519/
- FastAPI: https://fastapi.tiangolo.com/
- Uvicorn: https://www.uvicorn.org/
