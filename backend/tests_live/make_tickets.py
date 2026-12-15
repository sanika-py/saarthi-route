import json, sys
sys.path.insert(0, "/app/backend/tests_live")
from test_live_clerk_rbac import bapi, clerk_user, token_for
out = {}
for k in sys.argv[1:]:
    uid = clerk_user(f"{k}+clerk_test@example.com")
    out[k] = bapi("POST", "/sign_in_tokens", {"user_id": uid, "expires_in_seconds": 1200})["token"]
    out[k + "_jwt"] = token_for(uid)
json.dump(out, open("/tmp/tickets.json", "w"))
print("ok", list(out))
