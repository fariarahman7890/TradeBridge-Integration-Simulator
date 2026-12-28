import hashlib
import hmac
import json
SOH=chr(1)
def encode_fix(fields):
    """Educational FIX-style frame, not full FIX session protocol."""
    body="".join(f"{key}={value}{SOH}" for key,value in fields)
    if any(SOH in str(v) or "=" in str(v) or not str(k).isdigit() or str(k) in {"8","9","10"} for k,v in fields):
        raise ValueError("invalid tag/value")
    prefix=f"8=FIX.4.4{SOH}9={len(body.encode('ascii'))}{SOH}"+body
    return prefix+f"10={sum(prefix.encode('ascii'))%256:03d}{SOH}"
def parse_fix(message):
    try:
        if not message.endswith(SOH): raise ValueError("missing delimiter")
        parts=message.split(SOH)[:-1]
        pairs=[p.split("=",1) for p in parts]
        if len(pairs)<4 or pairs[0]!=["8","FIX.4.4"] or pairs[1][0]!="9" or pairs[-1][0]!="10":
            raise ValueError("invalid header/trailer")
        if any(len(p)!=2 or not p[0].isdigit() for p in pairs): raise ValueError("invalid tags")
        tags=dict(pairs)
        if len(tags)!=len(pairs): raise ValueError("duplicate tags")
        body=SOH.join(parts[2:-1])+SOH
        prefix=SOH.join(parts[:-1])+SOH
        if int(tags["9"])!=len(body.encode("ascii")): raise ValueError("invalid body length")
        if tags["10"]!=f"{sum(prefix.encode('ascii'))%256:03d}": raise ValueError("invalid checksum")
        return tags
    except (IndexError,UnicodeError,TypeError) as exc: raise ValueError("malformed frame") from exc
def sign(payload, secret):
    return hmac.new(secret.encode(),payload,hashlib.sha256).hexdigest()
def verify(payload,signature,secret):
    return hmac.compare_digest(sign(payload,secret),signature)
def canonical_json(data):
    return json.dumps(data,sort_keys=True,separators=(",",":")).encode()
