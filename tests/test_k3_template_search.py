import math
import pytest
from benchmarks.k3_template_search import BASE, OPT, certify, verify, mod_bound

@pytest.mark.parametrize("weights,target",[(BASE,13),(OPT,298)])
def test_certificates_and_tightness(weights,target):
    tree,stats=certify(weights,target)
    assert verify(weights,target,tree)==stats["nodes"]+stats["force_nodes"]
    with pytest.raises(ValueError) as err:
        certify(weights,target-1)
    witness=err.value.args[1]
    assert sum(weights[x] for x in witness)==target
    assert all(x+3*y not in witness for x in witness for y in witness)

def test_reject_invalid_certificate():
    with pytest.raises(AssertionError):
        verify(OPT,298,("bound",))
    with pytest.raises(AssertionError):
        verify(OPT,298,("force",2,3,7,("bound",)))

def test_transfer_scope():
    assert mod_bound(13,OPT,298) is None
    assert mod_bound(655,OPT,298) is None
    assert mod_bound(541,OPT,298)==160
    assert mod_bound(541,OPT,298)<(541-1)//3
    for n in range(1,14):
        assert mod_bound(n,OPT,298) is None or all(math.gcd(n,c)==1 for c in OPT)
