"""Certified epistemic decisions in a deliberately restricted formal domain.

This is not a natural-language theorem prover. Typed statements are compiled
to closed Lean propositions; exact finite probabilities and a rational,
zero-failures IID risk test are verified by the Lean kernel. Real-world model
completeness, labels, IID and frozen-policy assumptions remain external.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Mapping

LEAN_VERSION = "4.19.0"
CORE = Path(__file__).with_name("epistemic_core.lean")
MODULAR_CORE = Path(__file__).with_name("living_brain_core.lean")
K3_CORE = Path(__file__).with_name("k3_core.lean")
K3_THEOREMS = frozenset(['nodup_length_subset', 'canonical_mem', 'canonical_length', 'interval_nodup', 'interval_bounded', 'k3_interval_free', 'solve_three_aux', 'solve_three', 'k3_base_lower', 'lift_length', 'lift_free', 'k3_lift_lower', 'k3_nine_lower', 'mod3_mul_inj_small', 'equal_mod_three_d', 'fibre3_total', 'k3_project_fibre', 'k3_crt_upper', 'k3_crt_exact', 'k3_zero', 'k3_max_has_size', 'k3_candidate_lower', 'k3_nine_candidate_lower', 'k3_fold_lower', 'k3_formula_lower', 'negTwo_bounded', 'negTwo_injective', 'negTwo_sum', 'negTwo_relation', 'negTwo_twice', 'k3_triple_valid', 'k3_odd_upper', 'negTwo_mod3', 'k3_free_sublist', 'k3_fibre_upper', 'k3_restricted_nine_upper', 'k3_restricted_nine_exact', 'k3_odd_floor', 'k3_even_exact', 'k3_counterexample_has_multiple3'])
MAX_BATCH = 1000
SAFE_AXIOMS = frozenset({"propext", "Quot.sound", "Classical.choice"})

FINITE_ASSUMPTIONS = [
    "The stated finite outcome model is exhaustive and mutually exclusive.",
    "Each supplied multiplicity is correct; probability is proportional to multiplicity.",
    "Category 0 denotes the event of interest; all other categories are its complement.",
    "No statement about unmodeled real-world outcomes is made.",
]
AUDIT_ASSUMPTIONS = [
    "Accepted audit observations are genuinely IID Bernoulli errors with a fixed rational error probability.",
    "The decision policy, population, error definition, risk target, confidence and audit size were fixed before this audit.",
    "Labels are correct and no outcomes were omitted, retried or selected after inspection.",
    "The probability bound concerns the repeated-audit false-certification rate, not an individual answer's probability of truth.",
]


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def nat(v: Any, *, lo: int = 0, hi: int = 1_000_000) -> int:
    if type(v) is not int or not lo <= v <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return v


def fields(p: Mapping, required: set[str]) -> None:
    if not isinstance(p, dict) or set(p) != required:
        raise ValueError("unexpected or missing fields")


def fraction_object(f: Fraction) -> dict[str, int]:
    return {"numerator": f.numerator, "denominator": f.denominator}


@dataclass
class Proposal:
    decision: dict
    theorem: str | None = None  # Internal only: never accept user-supplied Lean.


def abstain(reason: str) -> Proposal:
    return Proposal({"status": "ABSTAIN", "reason": reason, "lean_verified": False})


def _integer(p: dict) -> Proposal:
    fields(p, {"kind", "op", "a", "b", "c"})
    a, b, c = (nat(p[x]) for x in ("a", "b", "c"))
    op = p["op"]
    if op == "add_eq":
        prop, yes = f"{a} + {b} = {c}", a+b == c
    elif op == "mul_eq":
        prop, yes = f"{a} * {b} = {c}", a*b == c
    elif op == "gcd_eq":
        prop, yes = f"Nat.gcd {a} {b} = {c}", math.gcd(a,b) == c
    elif op == "mod_eq":
        if not b: raise ValueError("modulus must be positive")
        prop, yes = f"{a} % {b} = {c}", a%b == c
    elif op == "le":
        prop, yes = f"{a} * {b} ≤ {c}", a*b <= c
    else:
        return abstain("unsupported mathematical proposition")
    conclusion = f"({prop})" if yes else f"¬ ({prop})"
    return Proposal(dict(status="PROVEN_TRUE" if yes else "PROVEN_FALSE",
                         proposition=prop, assumptions=["Natural-number arithmetic."], lean_verified=False),
                    f"theorem {{name}} : {conclusion} := by decide")


def _atoms(weights: list[tuple[int,int,int]]) -> str:
    return "[" + ", ".join(f"⟨{i},{w},{c}⟩" for i,w,c in weights) + "]"


def _finite(p: dict) -> Proposal:
    kind = p["kind"]
    extra = ""
    if kind == "partition":
        fields(p, {"kind", "weights"})
        if not isinstance(p["weights"], list) or not 2 <= len(p["weights"]) <= 12:
            raise ValueError("two to twelve exclusive categories required")
        w = [nat(v,lo=1) for v in p["weights"]]
        rows = [(i,v,i) for i,v in enumerate(w)]
        term = _atoms(rows); k = len(w)
    elif kind == "urn":
        fields(p, {"kind","good","bad"})
        a,b = nat(p["good"],lo=2,hi=1000),nat(p["bad"],lo=2,hi=1000)
        rows = [(0,a*(a-1),0),(1,2*a*b,1),(2,b*(b-1),2)]
        term=f"urnAtoms {a} {b}"; k=3
        extra=f" ∧ total xs = {a+b} * ({a+b}-1)"
    elif kind == "independent_pair":
        fields(p, {"kind","good1","bad1","good2","bad2"})
        a,b,c,d=(nat(p[x],lo=1,hi=1000) for x in ("good1","bad1","good2","bad2"))
        rows=[(0,a*c,0),(1,a*d,1),(2,b*c,2),(3,b*d,3)]
        term=f"coinAtoms {a} {b} {c} {d}"; k=4
        extra=f" ∧ total xs = ({a}+{b}) * ({c}+{d})"
    elif kind == "dice":
        fields(p, {"kind","sides","threshold"})
        s=nat(p["sides"],lo=3,hi=12); t=nat(p["threshold"],lo=4,hi=2*s+1)
        rows=[(i*s+j,1,0 if i+j+2>=t else 1 if i+j+3==t else 2)
              for i in range(s) for j in range(s)]
        term=f"diceAtoms {s} {t}"; k=3
        extra=f" ∧ total xs = {s} * {s}"
    elif kind == "conditional":
        fields(p, {"kind", "joint_weights"})
        v=p["joint_weights"]
        if not isinstance(v,list) or len(v)!=4:raise ValueError("four joint weights required")
        w=[nat(x,lo=1) for x in v]
        full=[(i,x,i) for i,x in enumerate(w)]
        rows=full[:2]; term=f"conditionalAtoms {_atoms(full)}"; k=2
        extra=f" ∧ total xs = {w[0]} + {w[1]}"
    else:
        return abstain("unknown finite outcome constructor")

    total=sum(w for _,w,_ in rows)
    per=[sum(w for _,w,c in rows if c==i) for i in range(k)]
    f=[Fraction(v,total) for v in per]
    categories=[dict(category=i,mass=per[i],probability=fraction_object(x)) for i,x in enumerate(f)]
    assumptions=list(FINITE_ASSUMPTIONS)
    if kind=="urn":
        assumptions.append("Uniform ordered drawing without replacement; categories both good, exactly one good, neither good.")
    elif kind=="independent_pair":
        assumptions.append("The two binary experiments are independent; weights multiply.")
    elif kind=="dice":
        assumptions.append("Two independent uniform dice; categories threshold met, one below, lower.")
    elif kind=="conditional":
        assumptions.append("Four joint weights encode event∧evidence, complement∧evidence, event∧¬evidence, complement∧¬evidence; condition on evidence.")
    # All reduced values bound to the exact Lean computation, including residual.
    claims=[f"valid {k} xs", f"total xs = {total}",
            f"categoryMasses {k} xs = {per}",f"(categoryMasses {k} xs).sum = total xs",
            f"mass 0 xs + other 0 xs = total xs",f"other 0 xs = {total-per[0]}"]
    for i,x in enumerate(f):
        claims += [f"mass {i} xs * {x.denominator} = total xs * {x.numerator}",
                   f"Nat.gcd {x.numerator} {x.denominator} = 1"]
    residual=1-f[0]
    claims.append(f"other 0 xs * {residual.denominator} = total xs * {residual.numerator}")
    theorem=f"theorem {{name}} : let xs := {term}; " + " ∧ ".join(claims)+extra+" := by decide"
    return Proposal(dict(status="EXACT_PROBABILITY", outcome_model=kind,
                         total_weight=total, categories=categories,
                         probability=fraction_object(f[0]), residual=fraction_object(residual),
                         assumptions=assumptions,lean_verified=False),theorem)


def _audit(p: dict) -> Proposal:
    fields(p, {"kind","n","errors","risk_num","risk_den","alpha_num","alpha_den",
               "iid_attested","frozen_attested","prespecified_attested","labels_attested"})
    n=nat(p["n"],lo=1,hi=1000); errors=nat(p["errors"],hi=n)
    rd=nat(p["risk_den"],lo=2,hi=1000); rn=nat(p["risk_num"],lo=1,hi=rd-1)
    ad=nat(p["alpha_den"],lo=2,hi=1000); an=nat(p["alpha_num"],lo=1,hi=ad-1)
    flags=["iid_attested","frozen_attested","prespecified_attested","labels_attested"]
    if not all(p[f] is True for f in flags):
        return abstain("required external audit assumptions not attested")
    if errors:
        return abstain("nonzero errors: this exact zero-failure procedure cannot certify")
    q=rd-rn
    lhs=ad*q**n; rhs=an*rd**n
    boundary=Fraction(q**n,rd**n)
    data=dict(observed_n=n,observed_errors=0,risk_target=fraction_object(Fraction(rn,rd)),
              confidence=fraction_object(1-Fraction(an,ad)),
              **{"null_boundary_false_certification":fraction_object(boundary)},
              assumptions=list(AUDIT_ASSUMPTIONS),lean_verified=False)
    inequality=f"{ad} * {q}^{n} ≤ {an} * {rd}^{n}"
    if lhs>rhs:
        return Proposal(dict(status="ABSTAIN",reason="insufficient audit size for requested guarantee",**data),
                        f"theorem {{name}} : ¬ ({inequality}) := by decide")
    theorem=f"""theorem {{name}} (good bad : Nat)
    (hnull : good * {rd} ≤ {q} * (good + bad)) :
    {ad} * allGoodMass good {n} ≤ {an} * allPathMass good bad {n} := by
  apply zero_failure_bound good bad {q} {rd} {an} {ad} {n} (by decide) hnull
  decide"""
    return Proposal(dict(status="STATISTICAL_GUARANTEE",**data),theorem)


def _modular_parity(p: dict) -> Proposal:
    fields(p, {"kind", "n", "b", "c", "claimed_max"})
    n = nat(p["n"],lo=2,hi=100_000)
    b,c = (nat(p[x],hi=n-1) for x in ("b","c"))
    m = nat(p["claimed_max"],hi=n)
    if n%2 or b%2!=1 or c%2:
        return abstain("parity theorem hypotheses do not hold")
    r=n//2
    statement=f"""theorem {{name}} :
      (oddResidues {r}).Sublist (List.range {n}) ∧
      modularFree {n} 1 {b} {c} (oddResidues {r}) = true ∧
      (oddResidues {r}).length = {r} ∧
      (∀ xs : List Nat, xs.Sublist (List.range {n}) →
          modularFree {n} 1 {b} {c} xs = true → xs.length ≤ {r}) := by
      exact modular_even_odd_exact {r} {b} {c} (by decide) (by decide) (by decide)"""
    return Proposal(dict(status="PROVEN_EXACT_MAXIMUM",n=n,a=1,b=b,c=c,claimed_max=m,
                         lower_bound=r,upper_bound=r,claim_correct=m==r,
                         witness_model="all odd residues, constructed by Lean",lean_verified=False,
                         assumptions=["Positive even modulus, odd b and even c; repeated coordinates allowed."]),statement)


def _modular(p: dict) -> Proposal:
    """Verify a concrete Living Brain candidate, not an extrapolated theorem."""
    fields(p, {"kind", "n", "a", "b", "c", "witness", "claimed_max"})
    n = nat(p["n"], lo=1, hi=100_000)
    a, b, c = (nat(p[x], hi=n-1) for x in ("a", "b", "c"))
    m = nat(p["claimed_max"], hi=n)
    raw = p["witness"]
    if not isinstance(raw, list) or len(raw)>128:
        return abstain("witness outside formal resource limit (128 residues)")
    # Reject malformed encodings; do not silently deduplicate.
    xs = [nat(x, hi=100_000) for x in raw]
    valid = len(xs)==len(set(xs)) and all(x<n for x in xs)
    ys = sorted(xs)
    members=set(xs)
    valid = valid and all((a*x+b*y+c)%n not in members for x in xs for y in xs)
    term = str(ys)
    args = f"{n} {a} {b} {c}"
    data = dict(n=n, a=a, b=b, c=c, claimed_max=m, witness=ys,
                witness_size=len(xs), lean_verified=False,
                assumptions=["Residues modulo n, canonical increasing lists representing subsets; repeated coordinates allowed."])
    spec = f"({term} : List Nat).Sublist (List.range {n}) ∧ modularFree {args} {term} = true"
    if not valid:
        return Proposal(dict(status="INVALID_WITNESS", **data), f"theorem {{name}} : ¬ ({spec}) := by decide")
    lb = len(xs)
    if a==1 and lb==n//2:
        statement = (f"theorem {{name}} : ({spec}) ∧ ({term} : List Nat).length = {lb} ∧ "
                     f"(∀ xs : List Nat, xs.Sublist (List.range {n}) → modularFree {args} xs = true → xs.length ≤ {lb}) := by\n"
                     f"  refine ⟨by decide, by decide, ?_⟩\n"
                     f"  exact modular_half_upper {n} {b} {c} (by decide)")
        return Proposal(dict(status="PROVEN_EXACT_MAXIMUM", lower_bound=lb, upper_bound=lb,
                             claim_correct=(m==lb), **data), statement)
    # Exhaustive upper bound only in a bounded domain; independent of solver metadata.
    if n <= 9:
        from itertools import combinations
        possible = any(all((a*x+b*y+c)%n not in zs for x in zs for y in zs)
                       for k in range(lb+1,n+1) for z in combinations(range(n),k)
                       for zs in [set(z)])
        if not possible:
            statement = (f"theorem {{name}} : ({spec}) ∧ ({term} : List Nat).length = {lb} ∧ "
                         f"(∀ xs : List Nat, xs.Sublist (List.range {n}) → modularFree {args} xs = true → xs.length ≤ {lb}) := by\n"
                         f"  refine ⟨by decide, by decide, ?_⟩\n"
                         f"  exact modular_upper {args} {lb} (by decide)")
            return Proposal(dict(status="PROVEN_EXACT_MAXIMUM", lower_bound=lb, upper_bound=lb,
                                 claim_correct=(m==lb), **data), statement)
    statement = f"theorem {{name}} : ({spec}) ∧ ({term} : List Nat).length = {lb}"
    status = "PROVEN_LOWER_BOUND"
    if lb > m:
        status = "REFUTED_UPPER_BOUND"
        statement += f" ∧ {m} < ({term} : List Nat).length"
    return Proposal(dict(status=status, lower_bound=lb, upper_bound=None,
                         claim_correct=False if lb>m else None, **data), statement+" := by decide")


def _k3_bounds(p: dict) -> Proposal:
    """Certify a constructive lower bound and symbolic universal upper bound.

    The maximizing divisor is chosen by Python, but Lean independently
    certifies the selected construction and upper bound. The generic
    theorem k3_formula_lower also proves the full formula is attainable.
    """
    fields(p, {"kind", "n"})
    n = nat(p["n"],lo=1,hi=1_000_000_000)
    if n%2==0:
        l=u=n//2
        theorem=f"theorem {{name}} : K3Maximum {n} {l} := k3_even_exact {l} (by decide)"
        construction={"type":"odd_residues"}
        method="parity"
    else:
        ds=set()
        for d in range(1,math.isqrt(n)+1):
            if n%d==0:ds.update((d,n//d))
        candidates=[((n//d)*((d+3)//5),d) for d in ds if d%3]
        if n%9==0:candidates.append((2*(n//9),9))
        l,d=max(candidates)
        if d==9:
            lower=f"k3_nine_lower {n//9}"
            construction={"type":"nine_lift","divisor":9,"base_size":2}
        else:
            lower=f"k3_lift_lower {d} {n//d} (by decide) (by decide)"
            construction={"type":"interval_lift","divisor":d,"base_size":(d+3)//5}
        u=(n-1)//3
        upper=f"k3_odd_floor {n} (by decide)"
        method="three_disjoint_dilates"
        if n%3==0 and n%9!=0:
            b=n//3; u=3*((b-1)//3)
            upper=f"k3_crt_upper {b} {(b-1)//3} (by decide) (by decide) (k3_odd_floor {b} (by decide))"
            method="crt_exact_reduction_then_three_dilates"
        theorem=(f"theorem {{name}} : K3HasSize {n} {l} ∧ "
                 f"(∀ xs : List Nat, xs.Sublist (List.range {n}) → modularFree {n} 1 3 0 xs=true → xs.length≤{u}) := by\n"
                 f"  exact ⟨{lower}, {upper}⟩")
    return Proposal(dict(status="PROVEN_EXACT_MAXIMUM" if l==u else "PROVEN_BOUNDS",
                         n=n,a=1,b=3,c=0,lower_bound=l,upper_bound=u,
                         witness_model=construction,upper_method=method,
                         maximum_known=l==u,lean_verified=False,
                         assumptions=["Positive modulus; residues form a set, and repeated coordinates are allowed."]),theorem)

def _k3_restricted(p: dict) -> Proposal:
    fields(p,{"kind","n"})
    n=nat(p["n"],lo=9,hi=1_000_000_000)
    if n%9 or n%2==0:return abstain("restricted theorem requires a positive odd multiple of 9")
    h=n//9
    theorem=f"""theorem {{name}} :
      (∃ xs : List Nat, xs.Sublist (List.range {n}) ∧ modularFree {n} 1 3 0 xs=true ∧
        k3NoMultiples3 xs ∧ xs.length={2*h}) ∧
      (∀ xs : List Nat, xs.Sublist (List.range {n}) → modularFree {n} 1 3 0 xs=true →
        k3NoMultiples3 xs → xs.length≤{2*h}) := k3_restricted_nine_exact {h} (by decide)"""
    return Proposal(dict(status="PROVEN_RESTRICTED_MAXIMUM",n=n,a=1,b=3,c=0,
                         lower_bound=2*h,upper_bound=2*h,maximum_known_in_restricted_domain=True,
                         scope="subsets excluding every multiple of 3; not the unrestricted maximum",
                         lean_verified=False,assumptions=["Positive odd multiple of 9; no element divisible by 3."]),theorem)


def propose(p: dict) -> Proposal:
    """Safe typed compiler; never treats text from a caller as Lean code."""
    try:
        if not isinstance(p,dict):return abstain("typed problem required")
        k=p.get("kind")
        if k=="arithmetic":return _integer(p)
        if k=="modular_candidate":return _modular(p)
        if k=="modular_parity":return _modular_parity(p)
        if k=="k3_bounds":return _k3_bounds(p)
        if k=="k3_restricted_nine":return _k3_restricted(p)
        if k in ("partition","urn","independent_pair","dice","conditional"):return _finite(p)
        if k=="zero_failure_audit":return _audit(p)
        return abstain("unsupported or underdetermined claim")
    except (ValueError,TypeError,KeyError,OverflowError) as e:
        return abstain(f"invalid model: {e}")


class CertifiedEpistemicEngine:
    """Verify typed claims using a pinned Lean executable; fail closed.

    The executable and packaged Lean source are trusted. User input is
    compiled only through allowlisted constructors; no raw Lean is accepted.
    """
    def __init__(self, lean: str | os.PathLike | None = None, *, timeout: float = 180):
        self.lean=(str(Path(lean).resolve()) if lean is not None else (shutil.which("lean") or ""))
        self.timeout=timeout

    def assess(self,p: dict) -> dict:
        return self.assess_many([p])[0]

    def assess_many(self,problems: list[dict], *, source_path: Path | None = None,
                    audit_path: Path | None = None) -> list[dict]:
        if not 1<=len(problems)<=MAX_BATCH:raise ValueError("batch size outside bounds")
        proposals=[propose(p) for p in problems]
        out=[]
        for i,(p,pr) in enumerate(zip(problems,proposals)):
            try: h=digest(canonical(p))
            except (TypeError,ValueError):h=None
            d=dict(pr.decision,problem_sha256=h,certificate=None)
            out.append(d)
        core=CORE.read_text()
        k3=any(isinstance(p,dict) and p.get("kind") in ("k3_bounds","k3_restricted_nine") and pr.theorem for p,pr in zip(problems,proposals))
        modular=k3 or any(isinstance(p,dict) and p.get("kind") in ("modular_candidate","modular_parity") and pr.theorem for p,pr in zip(problems,proposals))
        if modular:core+="\n"+MODULAR_CORE.read_text()
        if k3:core+="\n"+K3_CORE.read_text()
        names=[f"case_{i:04d}" for i,pr in enumerate(proposals) if pr.theorem]
        if not names:return out
        corps=[core,"\nnamespace Epistemic\n"]
        for i,pr in enumerate(proposals):
            if pr.theorem:
                name=f"case_{i:04d}"
                # Replace only our own internal placeholder.
                corps.append(pr.theorem.replace("{name}",name))
                corps.append(f"#print axioms {name}")
        corps.append("end Epistemic\n")
        source="\n".join(corps)
        sha=digest(source)
        if source_path is not None:Path(source_path).write_text(source)
        report={"source_sha256":sha,"core_sha256":digest(core),"expected_theorems":len(names),
                "lean_version":None,"verified":False,"error":None}
        try:
            if not self.lean:raise RuntimeError("Lean 4 is unavailable")
            v=subprocess.run([self.lean,"--version"],capture_output=True,text=True,timeout=20,check=True)
            report["lean_version"]=v.stdout.strip()
            if not re.search(r"version "+re.escape(LEAN_VERSION)+r"(?:[, )])",v.stdout):
                raise RuntimeError(f"unsupported Lean version; expected {LEAN_VERSION}")
            with tempfile.TemporaryDirectory(prefix="epistemic-") as tmp:
                f=Path(tmp)/"Certificate.lean";f.write_text(source)
                r=subprocess.run([self.lean,str(f)],cwd=tmp,capture_output=True,text=True,timeout=self.timeout)
            report["kernel_exit_code"]=r.returncode
            report["kernel_stdout"]=r.stdout
            report["kernel_stderr"]=r.stderr
            if r.returncode or re.search(r"\b(error|sorryAx|declaration uses 'sorry')\b",r.stdout+r.stderr):
                raise RuntimeError("Lean rejected certificate or used a prohibited axiom")
            seen={}
            for line in r.stdout.splitlines():
                m=re.fullmatch(r"'Epistemic\.([A-Za-z0-9_]+)' (?:does not depend on any axioms|depends on axioms: \[(.*?)\])",line.strip())
                if m:
                    axioms=set((m[2] or "").split(", "))-{""}
                    if not axioms<=SAFE_AXIOMS:
                        raise RuntimeError("unapproved axiom in "+m[1]+": "+str(axioms))
                    seen[m[1]]=sorted(axioms)
            expected=set(names)|{"mass_partition","good_power","path_power","zero_failure_bound"}
            if modular:expected|={"modular_free_spec","subsets_complete","modular_upper","bounded_nodup_length","shift_injective","modular_half_upper","odd_residues_length","odd_residues_free","modular_even_odd_exact"}
            if k3:expected|=K3_THEOREMS
            if not expected<=seen.keys():raise RuntimeError("missing theorem axiom audit")
            report["verified"]=True
            report["axiom_audit"]=seen
            for i,pr in enumerate(proposals):
                if pr.theorem:
                    name=f"case_{i:04d}"
                    out[i]["lean_verified"]=True
                    out[i]["certificate"]=dict(theorem="Epistemic."+name,source_sha256=sha,
                        core_sha256=digest(core),axioms=seen[name],lean_version=LEAN_VERSION,
                        decision_sha256=digest(canonical({k:v for k,v in out[i].items() if k!="certificate"})))
        except (OSError,RuntimeError,subprocess.SubprocessError) as e:
            report["error"]=str(e)
            for i,pr in enumerate(proposals):
                if pr.theorem:
                    out[i]={"status":"ABSTAIN","reason":"formal verification unavailable or failed",
                            "lean_verified":False,"certificate":None,"problem_sha256":out[i]["problem_sha256"]}
        if audit_path is not None:Path(audit_path).write_text(json.dumps(report,indent=2)+"\n")
        return out

    def recheck(self, problem: dict, result: dict) -> bool:
        """Recompile the typed problem, rerun Lean, compare all semantic fields.

        This does not trust a supplied hash as a signature. A certificate
        for a mutated probability, assumption or problem is rejected even
        if its ordinary hash has been recomputed by an attacker.
        """
        if not isinstance(result,dict) or not result.get("lean_verified"):
            return False
        cert=result.get("certificate")
        if not isinstance(cert,dict):return False
        supplied={k:v for k,v in result.items() if k!="certificate"}
        try:
            if cert.get("decision_sha256")!=digest(canonical(supplied)):return False
            actual=self.assess(problem)
            if not actual.get("lean_verified"):return False
            return supplied=={k:v for k,v in actual.items() if k!="certificate"}
        except (ValueError,TypeError):
            return False

    def audit_gate(self, accepted: list[bool], correct: list[bool], *, risk_num=2,risk_den=100,
                   alpha_num=5,alpha_den=100,iid_attested=False,frozen_attested=False,
                   prespecified_attested=False,labels_attested=False) -> dict:
        """Audit a frozen gate using separately supplied correctness labels.

        Only accepted decisions participate; no accepted rows means abstain.
        Attestation is a caller obligation, not established by Lean.
        """
        if len(accepted)!=len(correct) or not all(type(v) is bool for v in [*accepted,*correct]):
            return abstain("binary paired accepted/correct audit rows required").decision
        p=dict(kind="zero_failure_audit",n=sum(accepted),
               errors=sum(a and not c for a,c in zip(accepted,correct)),
               risk_num=risk_num,risk_den=risk_den,alpha_num=alpha_num,alpha_den=alpha_den,
               iid_attested=iid_attested,frozen_attested=frozen_attested,
               prespecified_attested=prespecified_attested,labels_attested=labels_attested)
        result=self.assess(p)
        result["audit_data_sha256"]=digest(canonical({"accepted":accepted,"correct":correct}))
        result["total_rows"]=len(accepted)
        return result

    def recheck_gate_audit(self, accepted: list[bool], correct: list[bool], result: dict, **assumptions) -> bool:
        """Recompute audit counts, digest, typed guarantee and kernel proof."""
        if not isinstance(result,dict) or not result.get("lean_verified"):
            return False
        actual=self.audit_gate(accepted,correct,**assumptions)
        return bool(actual.get("lean_verified")) and {k:v for k,v in actual.items() if k!="certificate"}=={k:v for k,v in result.items() if k!="certificate"}
