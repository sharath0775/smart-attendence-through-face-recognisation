import urllib.request
import json

BASE = "http://127.0.0.1:8000"

endpoints = [
    ("GET", "/api/health"),
    ("GET", "/api/students?active_only=true"),
    ("GET", "/api/attendance/today"),
    ("GET", "/api/attendance/periods"),
]

print("=" * 55)
print("  API ENDPOINT VERIFICATION")
print("=" * 55)

all_ok = True
for method, path in endpoints:
    url = BASE + path
    try:
        req = urllib.request.Request(url, method=method)
        with urllib.request.urlopen(req, timeout=5) as resp:
            status = resp.status
            body = json.loads(resp.read().decode())
            print(f"\n  {method} {path}")
            print(f"  Status : {status} OK")
            print(f"  Body   : {json.dumps(body, indent=2)[:200]}")
    except Exception as e:
        print(f"\n  {method} {path}")
        print(f"  ERROR  : {e}")
        all_ok = False

print("\n" + "=" * 55)
print("  ALL OK" if all_ok else "  SOME ENDPOINTS FAILED — see above")
print("=" * 55)
