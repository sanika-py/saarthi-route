# Testing: Emergent-managed Clerk (web)

On preview the app uses Clerk's development instance. Clerk's bot protection blocks sign-up and password sign-in from automated/headless browsers, and screenshot browsers may leave `<SignIn/>` loading. Both are expected, not bugs: never rewrite auth or drop Clerk because of them. Do not try to get past it with form automation, `setSession`, or handshake URLs.

## Backend (signed-in API calls)
Create a test user and a session token with the dev secret key (read from env, falling back to /app/backend/.env inside the script; never print the key or open .env with a view/cat tool):
```python
import os, json, urllib.request
def _dev_secret(name="CLERK_SECRET_KEY"):
    if os.environ.get(name): return os.environ[name]
    for path in ("/app/backend/.env", "/app/.env"):
        if os.path.exists(path):
            for line in open(path):
                if line.startswith(name + "="): return line.split("=", 1)[1].strip().strip('"')
    raise SystemExit(name + " is not set")
SK = _dev_secret()
def bapi(path, body):
    req = urllib.request.Request("https://api.clerk.com/v1" + path, data=json.dumps(body).encode(), method="POST",
        headers={"Authorization": "Bearer " + SK, "Content-Type": "application/json", "User-Agent": "emergent-test"})
    return json.load(urllib.request.urlopen(req))
user = bapi("/users", {"email_address": ["jane+clerk_test@example.com"], "password": "Test-pass-12345!", "skip_password_checks": True})
session = bapi("/sessions", {"user_id": user["id"]})
token = bapi(f"/sessions/{session['id']}/tokens", {"expires_in_seconds": 600})["jwt"]
# curl -H "Authorization: Bearer $token" "$REACT_APP_BACKEND_URL/api/<protected route>"  -> 200; without it -> 401
```
Always send a User-Agent header to api.clerk.com.

## Roles
Create test users this way, set their `role` and `"env": "preview"` directly in the `users` collection, record them in /app/memory/test_credentials.md, keep them after testing. Check: wrong role -> 403; no token -> 401; a `role` in a request body is ignored; a user demoted in the database is denied on the next call; demoting the only admin -> 409.

## UI (signed-in screens)
Create a one-time sign-in ticket, open `<preview_url>/sign-in`, wait for `window.Clerk?.loaded`, and sign in in page JS (do not pass `?__clerk_ticket=` in the URL):
```python
ticket = bapi("/sign_in_tokens", {"user_id": user["id"], "expires_in_seconds": 600})["token"]
#   const si = await window.Clerk.client.signIn.create({strategy: "ticket", ticket});
#   await window.Clerk.setActive({session: si.createdSessionId});
```
Verify: protected API 401 without token / 200 with; signed-in UI renders; sign-out returns to the signed-out UI.
