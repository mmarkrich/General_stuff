"""Smoke test for sealed-bid enforcement against the running API."""
import json
import urllib.request
import urllib.error

BASE = "http://127.0.0.1:8000"


def call(method, path, token=None, body=None):
    url = BASE + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req) as r:
            ct = r.headers.get("Content-Type", "")
            raw = r.read()
            return r.status, (json.loads(raw) if "json" in ct else raw)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw


def login(email):
    st, body = call("POST", "/api/auth/login", body={"email": email, "password": "Password1!"})
    assert st == 200, (email, st, body)
    return body["access_token"]


def main():
    results = []

    def check(name, cond, detail=""):
        results.append((name, cond, detail))
        print(f"[{'PASS' if cond else 'FAIL'}] {name}  {detail}")

    ecm = login("ecm@hawaiianelectric.com")
    buyer = login("buyer@hawaiianelectric.com")
    io = login("observer@puc.hawaii.gov")
    sun = login("lana@sunpacific.com")

    _, events = call("GET", "/api/events", token=ecm)
    e_open = next(e for e in events if e["status"] == "OPEN")
    e_closed = next(e for e in events if e["event_number"] == "IGP-2025-MAUI-007")
    check("OPEN event reports bids_sealed=True", e_open["bids_sealed"] is True)
    check("CLOSED event reports bids_sealed=False", e_closed["bids_sealed"] is False)

    # --- OPEN event: buyer must NOT see sealed bids in the document list ---
    _, buyer_docs = call("GET", f"/api/events/{e_open['id']}/documents", token=buyer)
    cats = {d["document_category"] for d in buyer_docs}
    check("Buyer list excludes BID_SUBMITTAL while sealed", "BID_SUBMITTAL" not in cats,
          f"categories={cats}")

    # --- but buyer DOES get metadata-only summary ---
    _, summary = call("GET", f"/api/events/{e_open['id']}/documents/sealed-summary", token=buyer)
    check("Buyer sealed-summary returns team metadata", len(summary) >= 2,
          f"teams={[s['team_name'] for s in summary]}")

    # --- proposer sees their OWN sealed bids ---
    _, sun_docs = call("GET", f"/api/events/{e_open['id']}/documents", token=sun)
    own_bids = [d for d in sun_docs if d["document_category"] == "BID_SUBMITTAL"]
    check("Proposer sees own sealed submittals", len(own_bids) >= 1, f"count={len(own_bids)}")

    # --- buyer attempt to DOWNLOAD a sealed bid -> 403 ---
    target_bid = own_bids[0]["id"]
    st, body = call("GET", f"/api/events/{e_open['id']}/documents/{target_bid}/download", token=buyer)
    check("Buyer download of sealed bid is blocked (403)", st == 403, f"status={st}")

    # --- the denial is recorded in the audit log (IO can see it) ---
    _, audit = call("GET", f"/api/events/{e_open['id']}/audit-log", token=io)
    denied = [a for a in audit if a["action"] == "ACCESS_DENIED_SEALED_BID"]
    check("Audit log records ACCESS_DENIED_SEALED_BID", len(denied) >= 1, f"count={len(denied)}")

    # --- proposer CAN download their own sealed bid ---
    st, _ = call("GET", f"/api/events/{e_open['id']}/documents/{target_bid}/download", token=sun)
    check("Proposer can download their own sealed bid", st == 200, f"status={st}")

    # --- CLOSED event: buyer CAN now see + download bids ---
    _, closed_docs = call("GET", f"/api/events/{e_closed['id']}/documents", token=buyer)
    closed_bids = [d for d in closed_docs if d["document_category"] == "BID_SUBMITTAL"]
    check("Buyer sees bids after close", len(closed_bids) >= 2, f"count={len(closed_bids)}")
    late = [d for d in closed_bids if d["is_late"]]
    check("Late submittal flagged after close", len(late) >= 1, f"late={len(late)}")
    if closed_bids:
        st, _ = call("GET", f"/api/events/{e_closed['id']}/documents/{closed_bids[0]['id']}/download", token=buyer)
        check("Buyer can download bid after close", st == 200, f"status={st}")

    # --- RBAC: buyer (BUYER_REP) cannot view audit log ---
    st, _ = call("GET", f"/api/events/{e_open['id']}/audit-log", token=buyer)
    check("BUYER_REP cannot view audit log (403)", st == 403, f"status={st}")

    # --- Sealed Bid Integrity Report (PDF) for IO ---
    st, body = call("GET", f"/api/events/{e_open['id']}/audit-log/sealed-bid-report", token=io)
    is_pdf = st == 200 and isinstance(body, (bytes, bytearray)) and body[:4] == b"%PDF"
    check("IO can generate Sealed Bid Integrity Report PDF", is_pdf, f"status={st}")

    # --- proposer cannot create events ---
    st, _ = call("POST", "/api/events", token=sun,
                 body={"title": "x", "event_number": "X-1", "island": "OAHU"})
    check("Proposer cannot create events (403)", st == 403, f"status={st}")

    passed = sum(1 for _, c, _ in results if c)
    print(f"\n{passed}/{len(results)} checks passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
