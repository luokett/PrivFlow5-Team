from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'01_项目源码'))
from privacy.vault import Vault
v=Vault()
ref=v.put('one','行程','审批','核验','样例',{'valid':True})
for t,a,p,target in [('one','审批','核验',True),('two','审批','核验',False),('one','财务','核验',False),('one','审批','留档',False)]:
    try:
        v.read(ref,t,a,p)
        allowed=True
    except PermissionError:allowed=False
    assert allowed==target
    print(t,a,p,'允许' if allowed else '拒绝')
v.revoke(ref,'one')
try:
    v.read(ref,'one','审批','核验')
    raise AssertionError('撤销后仍可读取')
except PermissionError:print('撤销后拒绝')
assert v.verify()
print('链校验通过')

