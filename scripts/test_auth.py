import httpx

BASE = "http://127.0.0.1:8000/v1"

# 1. login
r = httpx.post(f"{BASE}/auth/login", json={"email":"demo@agentscope.ai","password":"demo@1234"})
print("login:", r.status_code, r.json())
assert r.status_code == 200, "login failed"

token = r.json()["token"]
print("token:", token[:12], "...")

# 2. /me
r2 = httpx.get(f"{BASE}/auth/me", headers={"Authorization": f"Bearer {token}"})
print("me:", r2.status_code, r2.json())
assert r2.status_code == 200, "me failed"

# 3. wrong token should fail
r3 = httpx.get(f"{BASE}/auth/me", headers={"Authorization": "Bearer wrongtoken"})
print("me with wrong token:", r3.status_code)
assert r3.status_code == 401

print("AUTH TESTS PASSED")
