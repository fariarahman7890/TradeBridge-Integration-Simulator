import os
import tempfile
import unittest
from pathlib import Path
from app.protocol import encode_fix,parse_fix,sign,canonical_json
from app.store import OrderStore
class IntegrationTests(unittest.TestCase):
    def test_fix_roundtrip(self):
        frame=encode_fix([("35","D"),("11","sim-1"),("55","DEMO-A"),("54","1"),("38","10")])
        self.assertEqual(parse_fix(frame)["55"],"DEMO-A")
        with self.assertRaises(ValueError): parse_fix(frame.replace("DEMO-A","DEMO-B"))
    def test_idempotency(self):
        with tempfile.TemporaryDirectory() as d:
            store=OrderStore(Path(d)/"orders.db")
            order={"id":"1","symbol":"DEMO-A","side":"BUY","quantity":10}
            self.assertEqual(store.submit(order),store.submit(order))
            with self.assertRaises(ValueError): store.submit(dict(order,quantity=50))
            event={"id":"e1","order_id":"1","status":"filled"}
            self.assertEqual(store.apply_event(event),"applied")
            self.assertEqual(store.apply_event(event),"duplicate")
            with self.assertRaises(ValueError): store.apply_event(dict(event,id="e2",status="cancelled"))
    def test_http_and_webhook(self):
        from fastapi.testclient import TestClient
        from app import api
        old=api.DB
        old_secret=os.environ.get("WEBHOOK_SECRET")
        with tempfile.TemporaryDirectory() as d:
            try:
                api.DB=Path(d)/"orders.db"; os.environ["WEBHOOK_SECRET"]="test-only-secret"
                with TestClient(api.app) as c:
                    order={"id":"1","symbol":"DEMO-A","side":"BUY","quantity":10}
                    self.assertEqual(c.post("/orders",json=order).status_code,200)
                    payload=canonical_json({"id":"e1","order_id":"1","status":"filled"})
                    self.assertEqual(c.post("/webhook",content=payload,headers={"X-Signature":"bad"}).status_code,401)
                    headers={"X-Signature":sign(payload,"test-only-secret")}
                    self.assertEqual(c.post("/webhook",content=payload,headers=headers).json()["result"],"applied")
                    self.assertEqual(c.post("/webhook",content=payload,headers=headers).json()["result"],"duplicate")
            finally:
                api.DB=old
                if old_secret is None: os.environ.pop("WEBHOOK_SECRET",None)
                else: os.environ["WEBHOOK_SECRET"]=old_secret
