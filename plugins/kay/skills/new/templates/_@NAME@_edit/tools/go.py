"""색인을 다시 뽑고 고친 범위의 시험만 돌린다 — 평소 손으로 부르는 것은 이것 하나.

python _<이름>_edit/tools/go.py <이름 조각> …      이름에 조각이 든 시험만
python _<이름>_edit/tools/go.py --for <파일> …     그 파일에 달린 시험만 (색인 「고친 파일 ↔ 돌릴 시험」)
python _<이름>_edit/tools/go.py --all              전부 — 사람이 시킬 때만
python _<이름>_edit/tools/go.py --index            색인만

**왜 묶었나.** 고치고 나서 색인 뽑기를 잊으면 다음 판이 낡은 `파일:줄` 을 믿고 엉뚱한
자리를 판다. 시험을 돌리는 길에 색인을 끼워 두면 잊을 틈이 없다.

**왜 전부 안 돌리나.** 한 자리 고칠 때마다 전부를 돌리면 같은 답에 시간을 되풀이해
치르고 작업이 안 나간다. 관련 여부는 짐작하지 않고 색인이 센 짝을 쓴다.
"""
from __future__ import annotations

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EDIT = os.path.dirname(HERE)
CHECK = os.path.join(EDIT, "tests", "check.py")

# 고른 범위로는 안 걸리는데 어느 파일에서나 날 수 있는 실수를 잡는 시험 — 늘 끼운다.
# 시험 이름(docstring 첫 줄)을 적는다
ALWAYS = ("색인이 낡지 않음",)


def _run(args: list[str]) -> int:
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    sys.stdout.flush()            # 색인 알림이 시험 출력 뒤로 밀리지 않게
    return subprocess.call([sys.executable, *args], env=env)


def main(argv: list[str]) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.path.insert(0, HERE)
    import index                                     # noqa: E402 — 같은 폴더

    # 색인부터. 실패하면 시험도 안 돌린다 — 낡은 짝으로 고르면 돌아야 할 시험이 빠진다
    if index.main([]) != 0:
        print("[멈춤] 색인을 못 뽑음 — 시험을 돌리지 않음")
        return 1
    if "--index" in argv:
        return 0
    if not os.path.isfile(CHECK):
        print("[알림] tests/check.py 가 없음 — 색인만 뽑았음")
        return 0

    if "--all" in argv:
        return _run([CHECK, "--all"])

    if "--for" in argv:
        files = [a.replace("\\", "/") for a in argv[argv.index("--for") + 1:]]
        owned = index.test_owners()
        names: list[str] = []
        for f in files:
            # `<이름>/a/b.py` 로 줘도, `a/b.py` 로 줘도 같은 짝을 찾게
            rel = f.split(f"{index.NAME}/", 1)[-1]
            got = owned.get(rel, [])
            if not got:
                print(f"[알림] {rel} 에 달린 시험이 없음 — 이름 조각으로 고를 것")
            names += [n for n in got if n not in names]
        if not names:
            return _run([CHECK, "--exact", *ALWAYS])
        return _run([CHECK, "--exact", *names, *[a for a in ALWAYS if a not in names]])

    bits = [a for a in argv if not a.startswith("--")]
    if not bits:
        print(__doc__)
        return 2
    return _run([CHECK, *bits, *ALWAYS])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
