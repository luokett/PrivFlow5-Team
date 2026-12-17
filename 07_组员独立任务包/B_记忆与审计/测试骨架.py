"""新测试可以从这里开始。保存为新文件，填入自己的设计后执行。"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"01_项目源码"))
from privacy.vault import Vault

def grant(vault):
    return vault.put("row-01","行程","审批","差旅核验","票面凭据",{"valid":True},ttl=600)

def read_status(vault,ref,task,actor,purpose):
    try:
        vault.read(ref,task,actor,purpose)
    except PermissionError:
        return "拒绝"
    return "允许"

def my_cases(vault,ref):
    # 表格字段依次为编号、任务、访问者、用途、预期。
    # 新增跨任务、用途不匹配、过期前后、撤销后及并发用例。
    cases=[("样例","row-01","审批","差旅核验","允许")]
    for label,task,actor,purpose,expected in cases:
        decision=read_status(vault,ref,task,actor,purpose)
        print(label,task,actor,purpose,expected,decision)
        if decision!=expected:raise AssertionError(label)
    return len(cases)

if __name__=="__main__":
    v=Vault()
    try:
        n=my_cases(v,grant(v))
        print("已执行",n,"个样例。请另行记录自己设计的测试。")
    finally:v.engine.dispose()
