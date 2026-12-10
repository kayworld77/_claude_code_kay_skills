"""프로젝트 뼈대를 **지금 연 폴더에** 짓는다 — templates/ 를 베끼며 @NAME@·@ROOT@·@DATE@·@WHY@ 를 채운다.

python scaffold.py <루트 폴더> <이름> [--why <이름 고른 까닭>] [--dry]

- 루트 폴더는 보통 `.` (앱에서 연 폴더). 새 폴더를 한 겹 더 만들지 않는다 —
  앱은 폴더를 고르는 순간 그 폴더가 프로젝트가 되므로 그 안에 바로 지어야 한다
- 지을 파일이 하나라도 이미 있으면 아무것도 안 쓴다 — 남의 것을 덮지 않게.
  그 밖의 것(.git · .claude 폴더 등)은 있어도 된다
- --dry 는 지을 목록만 보여 준다
"""
import argparse
import datetime
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(os.path.dirname(HERE), "templates")


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="프로젝트 뼈대 짓기")
    ap.add_argument("root", help="뼈대를 지을 루트 폴더 (보통 . )")
    ap.add_argument("name", help="결과물 폴더 이름 (영어·숫자·_)")
    ap.add_argument("--why", default="", help="이름을 고른 까닭 — 결정기록 첫 줄에 들어감")
    ap.add_argument("--dry", action="store_true", help="쓰지 않고 목록만")
    a = ap.parse_args()

    # 툴이 짓는 폴더 이름은 영어 (공통 규칙). 빈칸·한글이 섞이면 명령·경로마다 따옴표가 필요해짐
    if not re.fullmatch(r"[A-Za-z0-9_]+", a.name):
        print(f"[멈춤] 이름은 영어·숫자·_ 만: {a.name!r}")
        return 2
    root = os.path.abspath(a.root)
    if not os.path.isdir(root):
        print(f"[멈춤] 폴더가 없음: {root}")
        return 1
    root_name = os.path.basename(root)

    marks = {"@NAME@": a.name, "@ROOT@": root_name,
             "@DATE@": datetime.date.today().isoformat(),
             "@WHY@": a.why or "(까닭을 적을 것)"}

    def fill(s: str) -> str:
        for k, v in marks.items():
            s = s.replace(k, v)
        return s

    plan = []
    for dirpath, _dirs, files in os.walk(TPL):
        rel = os.path.relpath(dirpath, TPL)
        for f in files:
            dst = os.path.normpath(os.path.join(root, fill(os.path.join(rel, f))))
            plan.append((os.path.join(dirpath, f), dst))
    # 빈 폴더는 git 이 안 담으므로 템플릿에 못 넣는다 — 여기서 짓는다.
    # 결과물 폴더는 프로젝트의 본체라 처음부터, _tmp 는 임시 파일 자리라 처음부터 (git 제외)
    dirs = [os.path.join(root, a.name), os.path.join(root, f"_{a.name}_edit", "_tmp")]

    clash = [dst for _src, dst in plan if os.path.exists(dst)]
    if clash:
        print("[멈춤] 이미 있는 파일 — 덮지 않음:")
        for c in clash:
            print(f"  {os.path.relpath(c, root)}")
        return 1

    print(f"[루트] {root}")
    for _src, dst in plan:
        print(f"  파일  {os.path.relpath(dst, root)}")
    for d in dirs:
        print(f"  폴더  {os.path.relpath(d, root)}{os.sep}")
    if a.dry:
        print("[미리 보기] 쓰지 않았음")
        return 0

    for src, dst in plan:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(src, "rb") as fh:
            data = fh.read()
        for k, v in marks.items():
            data = data.replace(k.encode(), v.encode("utf-8"))
        with open(dst, "wb") as fh:          # 바이트 그대로 — 줄끝을 바꾸지 않음
            fh.write(data)
    for d in dirs:
        os.makedirs(d, exist_ok=True)
    print(f"[다 지음] 파일 {len(plan)}개 · 폴더 {len(dirs)}개")
    # 루트 이름은 짓는 쪽이 못 바꾼다 — 앱이 그 폴더를 열고 있어 윈도가 이름 바꾸기를 막는다
    if not root_name.endswith(f"{a.name}_work"):
        print(f"[알림] 루트 이름 「{root_name}」 이 이름과 안 맞음 — 일을 시작하기 전에 "
              f"앱을 닫고 「<번호>_{a.name}_work」 로 바꿔 다시 열 것 "
              "(일을 시작한 뒤 바꾸면 경로로 묶인 기억이 끊김)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
