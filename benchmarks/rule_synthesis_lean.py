"""Emit finite Lean 4 theorems directly from a frozen synthesized archive."""
import argparse
import json
from pathlib import Path
from mlx_abstain.rule_synthesis import Rule

def emit(archive):
    lines=["-- Generated from the frozen rule archive, not manually authored.",
           "import Std", "set_option maxHeartbeats 0",""]
    for row in archive["rules"]:
        r=Rule.parse(row)
        names=[f"x{i}" for i in range(r.n)]
        premise=" ∧ ".join("¬ ("+" ∧ ".join(f"{names[i]} = true" for i in e)+")" for e in r.edges)
        total=" + ".join(f"(if {x} then (1 : Nat) else 0)" for x in names)
        name="rule_"+r.id
        lines += [f"theorem {name} ({' '.join(names)} : Bool) :",
                  f"    ({premise}) → {total} ≤ {r.rhs} := by",
                  "  "+" <;> ".join(f"cases {x}" for x in names)+" <;> decide",
                  f"#print axioms {name}",""]
    return "\n".join(lines)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("archive",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();a.output.write_text(emit(json.loads(a.archive.read_text())))
