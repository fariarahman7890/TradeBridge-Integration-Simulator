import sqlite3
class OrderStore:
    def __init__(self,path):
        self.path=path
        with sqlite3.connect(path) as db:
            db.executescript("CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, symbol TEXT, side TEXT, quantity INTEGER, status TEXT); CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, order_id TEXT, status TEXT);")
    def submit(self, order):
        with sqlite3.connect(self.path) as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT id,symbol,side,quantity,status FROM orders WHERE id=?",(order["id"],)).fetchone()
            expected=(order["id"],order["symbol"],order["side"],order["quantity"])
            if row is not None and row[:4]!=expected: raise ValueError("idempotency key conflict")
            if row is None:
                db.execute("INSERT INTO orders VALUES(?,?,?,?,?)",(*expected,"accepted"))
            return dict(zip(["id","symbol","side","quantity","status"],row or (*expected,"accepted")))
    def apply_event(self,event):
        with sqlite3.connect(self.path) as db:
            db.execute("BEGIN IMMEDIATE")
            prev=db.execute("SELECT order_id,status FROM events WHERE id=?",(event["id"],)).fetchone()
            if prev:
                if prev!=(event["order_id"],event["status"]): raise ValueError("event ID conflict")
                return "duplicate"
            order=db.execute("SELECT status FROM orders WHERE id=?",(event["order_id"],)).fetchone()
            if not order: raise ValueError("unknown order")
            if order[0]!="accepted" or event["status"] not in ("filled","cancelled","rejected"):
                raise ValueError("invalid transition")
            db.execute("UPDATE orders SET status=? WHERE id=?",(event["status"],event["order_id"]))
            db.execute("INSERT INTO events VALUES(?,?,?)",(event["id"],event["order_id"],event["status"]))
            return "applied"
