"""시험 모음 — `t_` 로 시작하는 함수 하나가 시험 하나, docstring 첫 줄이 그 이름.

평소에는 직접 부르지 말고 `tools/go.py` 로 (색인을 먼저 뽑고 고른 것만 돌린다).

python _<이름>_edit/tests/check.py <이름 조각> …   이름에 조각이 든 것만
python _<이름>_edit/tests/check.py --exact <이름> … 이름이 꼭 같은 것만
python _<이름>_edit/tests/check.py --all           전부 (NET 제외)

시험을 쓰는 법:
- **결과물 모듈은 시험 함수 안에서 들여올 것** — 색인이 그것으로 「고친 파일 ↔ 돌릴 시험」 을 센다
- 바깥(남의 서버·진짜 설정 파일)에 닿는 시험은 `NET` 에 이름을 적을 것 — 이름을 댈 때만 돈다
- 틀리면 `assert` 로 터뜨릴 것. 메시지에 본 값을 담으면 다시 돌리지 않고 읽힌다
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
EDIT = os.path.dirname(HERE)
ROOT = os.path.dirname(EDIT)
_got = re.fullmatch(r"_(.+)_edit", os.path.basename(EDIT))
NAME = _got.group(1) if _got else ""
sys.path.insert(0, ROOT)          # `from <이름> import …` 이 되게

# 바깥에 닿는 시험 이름 — 이름을 꼭 댈 때만 돈다
NET: tuple = ()


def t_index_fresh():
    """색인이 낡지 않음"""
    tool = os.path.join(EDIT, "tools", "index.py")
    run = subprocess.run([sys.executable, tool, "--check"], capture_output=True,
                         text=True, encoding="utf-8",
                         env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    assert run.returncode == 0, (run.stdout + run.stderr).strip()


# ---------------------------------------------------------------- 여기 아래에 시험을 더할 것


def _first_line(doc: str) -> str:
    for line in (doc or "").strip().split("\n"):
        if line.strip():
            return line.strip()
    return ""


def _tests() -> list[tuple[str, object]]:
    found = [(_first_line(fn.__doc__) or name, fn) for name, fn in globals().items()
             if name.startswith("t_") and callable(fn)]
    return found


def main(argv: list[str]) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    every = _tests()
    if "--exact" in argv:
        want = set(a for a in argv if not a.startswith("--"))
        picked = [(n, f) for n, f in every if n in want]
    elif "--all" in argv:
        picked = [(n, f) for n, f in every if n not in NET]
    else:
        bits = [a for a in argv if not a.startswith("--")]
        if not bits:
            print(__doc__)
            return 2
        picked = [(n, f) for n, f in every
                  if any(b in n for b in bits) and (n not in NET or n in bits)]
    if not picked:
        print("[멈춤] 고른 시험이 없음 — 이름을 확인할 것")
        return 2

    failed = []
    start = time.time()
    for name, fn in picked:
        t0 = time.time()
        try:
            fn()
            print(f"  통과  {name}  ({time.time() - t0:.1f}초)")
        except Exception:
            failed.append(name)
            print(f"[{name}]")                      # 깨진 이름은 통째로 [이름] 인 줄
            print(traceback.format_exc().rstrip())
    print(f"\n돈 시험 {len(picked)}개 / 전체 {len(every)}개 · 깨짐 {len(failed)}개 · "
          f"{time.time() - start:.1f}초")
    if failed:
        print("깨진 것: " + " · ".join(failed))
        return 1
    print("모두 통과")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
