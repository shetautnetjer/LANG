"""Explicit external SDK/native/Z3 paths; opt-in replay; no network."""
from contextlib import closing
import argparse,pathlib,sqlite3,sys,tempfile
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"tools"))
from verification_replay import replay_implication
p=argparse.ArgumentParser();p.add_argument("--sdk",type=pathlib.Path,required=True);p.add_argument("--native",type=pathlib.Path,required=True);p.add_argument("--z3",type=pathlib.Path,required=True);a=p.parse_args()
sys.path.insert(0,str(a.sdk.resolve()/"tools"))
from verified_dispatcher import VerifiedDispatcher,filehash
with tempfile.TemporaryDirectory() as td:
 db=pathlib.Path(td)/"registry"
 with closing(sqlite3.connect(db)) as conn, conn as c:
  c.execute("create table equations(equation_id text,version integer,formula text,source_id text)");c.execute("insert into equations values('M030',1,'SAT(A) AND UNSAT(A AND NOT C)','synthetic')");c.execute("create view current_equations as select * from equations")
 with VerifiedDispatcher(catalog=db,registry_sha=filehash(db),native=a.native,native_sha=filehash(a.native),solver=a.z3,solver_sha=filehash(a.z3),cache_capacity=4) as d:
  ctx={"source_epoch":1,"source_sha":"a"*64,"scope_sha":"b"*64}
  r={"equation_id":"M030","version":1,"inputs":{"vars":{"x":[0,2]},"premises":[{"lhs":"x","op":"ge","rhs":1}],"claim":{"lhs":"x","op":"gt","rhs":0}}}
  assert replay_implication(d,r,**ctx)["status"]=="VERIFIED_TRUE"
  assert replay_implication(d,r,**ctx)["cache_hit"]
  r["inputs"]["premises"]=[{"lhs":"x","op":"gt","rhs":2}]
  assert replay_implication(d,r,**ctx)["status"]=="DEFER"
  assert not replay_implication(d,{"equation_id":"M031"},**ctx)["action_authorized"]
# A correctly hash-pinned registry must still match installed semantics.
with tempfile.TemporaryDirectory() as td:
 db=pathlib.Path(td)/"registry"
 with closing(sqlite3.connect(db)) as conn, conn as c:
  c.execute("create table current_equations(equation_id text,version integer,formula text,source_id text)")
  c.execute("insert into current_equations values(?,1,?,?)",("M030","SAT(A) AND SAT(A AND NOT C)","synthetic-negative"))
 with VerifiedDispatcher(catalog=db,registry_sha=filehash(db),native=a.native,native_sha=filehash(a.native),solver=a.z3,solver_sha=filehash(a.z3),cache_capacity=4) as d:
  ctx={"source_epoch":1,"source_sha":"a"*64,"scope_sha":"b"*64}
  r={"equation_id":"M030","version":1,"inputs":{"vars":{"x":[0,2]},"premises":[{"lhs":"x","op":"ge","rhs":1}],"claim":{"lhs":"x","op":"gt","rhs":0}}}
  for _ in range(2):
   result=replay_implication(d,r,**ctx);receipt=result
   if receipt["status"]!="DEFER" or receipt["reason"]!="registry_formula_mismatch" or receipt["native"] is not None or receipt["solver"] is not None or receipt["cache_hit"] or result["action_authorized"]:raise RuntimeError(result)
print("LANG bounded implication replay passed")
