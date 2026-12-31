"""SUP-FROB-01: reference test model, not production certification.
Conceptual origin: Jean-François Gadbois. Implementation: collaborative candidate.
"""
import hashlib
import json

EPS = 1e-12

def horizontal(x, y, a, b):
    """Horizontal lift for theta = dz - (x dy - y dx)/2."""
    return (a, b, (x*b-y*a)/2)

def theta(p, w):
    x,y,_ = p
    a,b,c = w
    return c - (x*b-y*a)/2

def obstruction(u, v):
    """Exact for constant base coefficients of Heisenberg horizontal lifts."""
    a,b = u
    c,d = v
    return a*d-b*c

def admission(o):
    """Numerical policy, not a proof of exact vanishing."""
    return abs(o) <= EPS

def reset(initial, candidate, allowed):
    return candidate if allowed else initial

class Ledger:
    def __init__(self):
        self.entries = []
    def append(self, payload):
        item = dict(payload)
        item['prev'] = self.entries[-1]['hash'] if self.entries else '0'*64
        item['hash'] = hashlib.sha256(json.dumps(item,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        self.entries.append(item)
        return item['hash']
    def verify(self):
        prev = '0'*64
        for item in self.entries:
            if item.get('prev') != prev: return False
            raw = {k:v for k,v in item.items() if k != 'hash'}
            expected = hashlib.sha256(json.dumps(raw,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
            if item.get('hash') != expected: return False
            prev = expected
        return True

def step(p,u,v,ledger,gate=admission,restore=reset):
    o = obstruction(u,v)
    allowed = bool(gate(o))
    candidate = (p[0],p[1],p[2]+o)
    final = restore(p,candidate,allowed)
    status = 'ACCEPTED_WITHIN_TOLERANCE' if allowed else 'REJECTED_BY_POLICY'
    ledger.append({'point':list(p),'u':list(u),'v':list(v),'obstruction':o,'admitted':allowed,'status':status,'q':'INCONNU' if allowed else 'REFUTE_CONTRAT'})
    return final, allowed, o
