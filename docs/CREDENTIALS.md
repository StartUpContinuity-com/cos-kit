# Credentials and authentication — R2.20

## Security boundary
The local candidate is a single OS user's installation, not a sandbox against arbitrary programs running with the same UID. A trusted connector is publisher-reviewed code, not a model-supplied callback. The local command line cannot prove that a human, rather than an agent with terminal access, has typed YES. Use a separate trusted terminal outside the harness. Production enterprise isolation requires a distinct service identity, authenticated IPC, and verified user-presence / approval flow.

## Storage
- `data/credentials/vault.json`: AES-256-GCM sealed password/API-token/refresh-token/browser-session records. Random salt, scrypt N=32768 r=8 p=1, random nonce and authenticated metadata. Provider, origin, status, account label and ID are metadata, not secrets; they remain visible. The passphrase is not persisted. Do not use email or a weak password as the vault passphrase. Python memory is not guaranteed securely wiped; protect swap, crash dumps and the OS account. The cryptography package is a required reviewed dependency for this feature.
- Valkey: `--network none`, no TCP listener (`--port 0`), Unix socket inside the container mode 0700, constrained ACL, no RDB/AOF, no persistent volume. Only COS-owned Podman exec path uses SETEX/GETDEL/DEL/TTL/PING. It stores a sealed credential ID and origin/purpose/expiry metadata, never plaintext passwords/tokens. Leases expire after 1–300 seconds, are one-use, and are bound to exact HTTPS origin and purpose. Loss of Valkey means loss of temporary leases, not customer credentials. No general Valkey access tool.
- `Vault.consume_for_connector` is an internal library interface only. It rechecks revocation and lease binding and never returns the secret or callback result. A real authenticated connector is not included. Do not implement a generic credential getter. User consent, connector identity and purpose must be bound outside the LLM.

## Operator workflow
Use a trusted independent terminal. Do not paste secrets into AI, chat, command arguments, files, environment variables or log output. If previously disclosed, consider provider-side rotation.
```
COS="$HOME/.local/cos-kit/bin/cos-kit.py"
python3 "$COS" credential init
python3 "$COS" credential add crm https://crm.example.com api-token --account work
python3 "$COS" credential list
python3 "$COS" credential lease CREDENTIAL_ID https://crm.example.com crm.read --ttl 120
python3 "$COS" credential revoke CREDENTIAL_ID
```
The lease command requires the reviewed Valkey image lock, running local rootless Podman and an unlocked vault. No raw secret is returned. A consumer must be implemented and independently qualified before these leases can perform business actions. Local revoke does not revoke the upstream credential; contact the provider. Revoked ciphertext remains for controlled retention; no automatic deletion. Recovery of a vault needs the original passphrase. Backups include encrypted vault records, not active Valkey leases; store passphrase separately and maintain independent encrypted backups.

## Future production authentication
- Prefer provider OAuth authorization-code + PKCE, system browser, state/nonce and exact redirect registration. Broker owns callback, token exchange and refresh; validate issuer/audience/expiry, scope and recipient. Never collect MFA codes or CAPTCHA in the agent session. Require user reauthentication where necessary.
- Browser sessions: per-provider isolated profiles, user-controlled login window with screenshots/action logs paused during secret entry, encrypted storage-state export only for authorised domains. No shared personal Chrome profile. A provider may prohibit persistence; respect policy and MFA. Browser session storage is not wired into this candidate.
- Add OS keychain/Secret Service, macOS Keychain, Windows Credential Manager or optional OpenBao for unattended enterprise mode. Avoid storing an automatic unlock password next to ciphertext. Separate access tokens, refresh tokens and signing keys; use provider revocation and rotation. Test key rotation, lease replay, token refresh races, tampering, missing vault, denial and restoration. Never expose bearer tokens in generated documents, prompts, browser traces, clipboard or logs.
