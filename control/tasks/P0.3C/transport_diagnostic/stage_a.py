"""Receipt-only compatibility check. Local owner evidence is mandatory."""
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe import Probe, field, main

class StageA(Probe):
    def __init__(self,path,settings,clock=time.time):
        origin=field(settings.get("origin"),r"A[A-Z0-9]{8,15}")
        if not origin or origin==settings["app_id"]:
            raise ValueError("verified distinct origin required")
        self.origin=origin
        super().__init__(path,settings,clock)

    def category(self,p,e,eid,stamp):
        reason=super().category(p,e,eid,stamp)
        if reason!="app_id" or e["app_id"]!=self.origin:
            return reason
        # Reapply the complete original predicate, including later exclusions.
        remaining={k:v for k,v in e.items() if k!="app_id"}
        reason=super().category(p,remaining,eid,stamp)
        if reason is None:
            self.mark("origin_match")
        return reason

def configured(path,s):
    pin=json.loads((Path(os.environ["CREDENTIALS_DIRECTORY"])/"origin").read_bytes())
    if pin.get("purpose")!="004-A" or any(pin.get(k)!=s[k] for k in ("team","channel","sender","app_id")):
        raise PermissionError()
    return StageA(path,dict(s,origin=pin["origin"]))

if __name__=="__main__":
    main(configured)
