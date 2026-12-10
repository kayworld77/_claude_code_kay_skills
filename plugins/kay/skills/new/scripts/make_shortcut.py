"""바로가기(.lnk)를 짓는다 — 대상 · 시작 위치(대상 폴더) · 아이콘.

python make_shortcut.py <대상 파일> [--lnk <바로가기 경로>] [--icon <아이콘 파일>]

--lnk 를 안 주면 대상이 든 폴더에 「<폴더 이름의 _ 를 빈칸으로>.lnk」
(예: Photo_Renamer/Start Renamer.bat → Photo_Renamer/Photo Renamer.lnk)
"""
import argparse
import os
import subprocess
import sys

# 경로는 환경변수로 넘긴다 — 빈칸·괄호가 든 경로를 PowerShell 명령 글에 박으면 따옴표가 꼬임
PS = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:SC_LNK);"
      "$s.TargetPath=$env:SC_TGT;$s.WorkingDirectory=$env:SC_DIR;"
      "if($env:SC_ICO){$s.IconLocation=$env:SC_ICO+',0'};$s.Save()")


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="바로가기 짓기")
    ap.add_argument("target", help="바로가기가 가리킬 실행 파일 (.bat·.exe)")
    ap.add_argument("--lnk", help="바로가기 경로")
    ap.add_argument("--icon", help="아이콘 파일 (.ico·.exe)")
    a = ap.parse_args()

    tgt = os.path.abspath(a.target)
    if not os.path.isfile(tgt):
        print(f"[멈춤] 대상이 없음: {tgt}")
        return 1
    folder = os.path.dirname(tgt)
    lnk = os.path.abspath(a.lnk) if a.lnk else os.path.join(
        folder, os.path.basename(folder).replace("_", " ") + ".lnk")
    ico = os.path.abspath(a.icon) if a.icon else ""
    env = dict(os.environ, SC_LNK=lnk, SC_TGT=tgt, SC_DIR=folder, SC_ICO=ico)
    # 바깥 프로그램은 창 없이 (콘솔이 번쩍 뜨지 않게)
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", PS],
                       env=env, capture_output=True, text=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode or not os.path.isfile(lnk):
        print(f"[실패] {r.stderr.strip() or '바로가기가 안 생김'}")
        return 1
    print(f"[바로가기] {lnk} → {tgt}")
    print("  *.lnk 는 git 제외 — 프로그램이 켤 때 그 PC 경로로 다시 짓게 할 것")
    return 0


if __name__ == "__main__":
    sys.exit(main())
