import os
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Request, Header
from pydantic import BaseModel,Field,ValidationError
from app.store import OrderStore
from app.protocol import parse_fix,verify
app=FastAPI(title="TradeBridge — mock integration",version="1.0")
DB=Path("orders.db")
class Order(BaseModel):
    id:str=Field(min_length=1,max_length=64)
    symbol:Literal["DEMO-A","DEMO-B","DEMO-C"]
    side:Literal["BUY","SELL"]
    quantity:int=Field(gt=0,le=10000)
class Event(BaseModel):
    id:str=Field(min_length=1,max_length=64)
    order_id:str=Field(min_length=1,max_length=64)
    status:Literal["filled","cancelled","rejected"]
class FixMessage(BaseModel):
    message:str=Field(max_length=4000)
@app.get("/health")
def health(): return {"status":"ok","environment":"simulation"}
@app.post("/orders")
def submit(order:Order):
    try: return OrderStore(DB).submit(order.model_dump())
    except ValueError as exc: raise HTTPException(409,str(exc))
@app.post("/fix/validate")
def fix(payload:FixMessage):
    try: return {"valid":True,"tags":parse_fix(payload.message)}
    except ValueError as exc: raise HTTPException(400,str(exc))
@app.post("/webhook")
async def webhook(request:Request,x_signature:str=Header(default="")):
    secret=os.environ.get("WEBHOOK_SECRET")
    if not secret: raise HTTPException(503,"Configure WEBHOOK_SECRET")
    raw=await request.body()
    if len(raw)>10000: raise HTTPException(413,"Request too large")
    if not verify(raw,x_signature,secret): raise HTTPException(401,"Invalid signature")
    try:
        event=Event.model_validate_json(raw)
        return {"result":OrderStore(DB).apply_event(event.model_dump())}
    except ValidationError: raise HTTPException(422,"Invalid event")
    except ValueError as exc: raise HTTPException(409,str(exc))
