# 도구가 **프로젝트 폴더 밖**을 가리키면 확인창을 띄우는 자 (PreToolUse).
#
# 왜 있나 — 한 폴더에서 일하다 `find /h/temp …` 로 윗폴더를 뒤지고, 거기서 나온 남의 파일까지
# 읽은 일이 있었다. 공통 규칙 「폴더 밖으로는 허가를 받고 나간다」 를 모델 판단에만 맡기지 않고
# 여기서 실제로 묻는다. **막지 않고 묻는다** — 밖을 봐야 하는 일도 있으니 deny 가 아니라 ask.
#
# **좁게 잡는다.** 겉모습이 길인 것을 다 걸면 `sed 's/a/b/'`·`https://…`·`taskkill //PID` 까지
# 걸린다. 그래서 드라이브가 붙은 길(/h/x · //h/x · H:/x · H:\x)과 `..` 로 거슬러 오르는 길만 본다.
#
# 잘못 묻던 두 경우 (2026-12-11):
# - **루트를 셸의 현재 폴더(cwd)로 잡았다.** 셸이 하위 폴더로 `cd` 하면 루트가 따라 좁아져, 프로젝트
#   안의 파일을 밖이라 했다. 루트는 세션이 연 폴더(CLAUDE_PROJECT_DIR)로 — 폴더를 옮기거나 이름을
#   바꿔도 그 세션이 연 자리를 그대로 따라간다. 적어 둔 경로가 없다
# - **길을 빈칸에서 잘랐다.** `"D:\(  My Work  )\x"` 의 앞머리 `D:\(` 만 남아 다른 폴더가 됐다.
#   따옴표 안은 빈칸까지 한 길로 읽는다. 괄호는 상관없고 빈칸이 문제였다
import json
import os
import re
import sys

# 프로젝트 밖이어도 묻지 않을 자리 — 도구가 스스로 쓰라고 정해 준 곳들. 여기까지 물으면
# 확인창이 일하는 내내 뜬다
ALLOW = (
    os.path.expanduser("~/.claude"),                       # 설정·기억·플러그인
    os.path.join(os.environ.get("TEMP", ""), "claude"),     # 세션 스크래치패드
    os.path.join(os.environ.get("TMP", ""), "claude"),
)

_STOP = r"\s\"'|;>`"                                       # 따옴표 밖 길의 끝
_PATHS = re.compile(
    r"(?<![A-Za-z0-9_:])"                  # 앞이 글자·콜론이면 URL 이나 다른 낱말의 꼬리
    rf"(//?[A-Za-z]/[^{_STOP}]*"           # /h/temp/…  //h/temp/…  (MSYS)
    rf"|[A-Za-z]:[\\/][^{_STOP}]*"         # H:/temp/…  H:\temp\…
    rf"|\.\.(?:[\\/][^{_STOP}]*)?)"        # ..  ../..  ..\x
)
# 따옴표째 길 하나 — 앞에서 뒤까지 빈칸 포함
_WHOLE = re.compile(r"^\s*(//?[A-Za-z]/.*|[A-Za-z]:[\\/].*|\.\.(?:[\\/].*)?)\s*$", re.S)
_QUOTED = re.compile(r"\"([^\"]*)\"|'([^']*)'")


def _real(path):
    try:
        return os.path.realpath(os.path.abspath(path)).replace("\\", "/").rstrip("/").lower()
    except Exception:
        return ""


def _msys(token):
    """`/h/temp` · `//h/temp` 를 `H:/temp` 로. 아니면 그대로."""
    got = re.match(r"//?([A-Za-z])(/.*)?$", token, re.S)
    return f"{got.group(1)}:{got.group(2) or '/'}" if got else token


def _inside(path, root):
    return path == root or path.startswith(root + "/")


def tokens(said):
    """명령 글에서 길을 캔다. 따옴표째 길이면 빈칸까지 통째로, 아니면 빈칸에서 끊는다."""
    out = []
    rest = []
    last = 0
    for m in _QUOTED.finditer(said):
        rest.append(said[last:m.start()])
        last = m.end()
        inner = m.group(1) if m.group(1) is not None else m.group(2)
        whole = _WHOLE.match(inner)
        if whole:
            out.append(whole.group(1))
        else:                                   # `python -c "open('D:/x')"` 처럼 글 속에 든 길
            out += _PATHS.findall(inner)
    rest.append(said[last:])
    out += _PATHS.findall(" ".join(rest))
    return out


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return                                  # 읽을 것이 없으면 그냥 지나간다
    got = payload.get("tool_input") or {}
    said = got.get("command") or ""
    # Bash 가 아닌 도구(Read·Glob·Grep…)는 길을 칸에 그대로 들고 온다
    plain = [got[key] for key in ("file_path", "path", "notebook_path")
             if isinstance(got.get(key), str) and got[key]]
    if not said and not plain:
        return

    root = _real(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd())
    if not root:
        return
    # 상대 길은 셸이 지금 선 자리에서 푼다 — 루트와 다를 수 있다
    here = payload.get("cwd") or root
    safe = [p for p in (_real(a) for a in ALLOW if a) if p]

    out = []
    for token in plain + tokens(said):
        spot = _real(os.path.join(here, _msys(token)))
        if not spot or _inside(spot, root) or any(_inside(spot, s) for s in safe):
            continue
        if token not in out:
            out.append(token)

    if not out:
        return
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason":
            "프로젝트 폴더 밖입니다 — " + " · ".join(out[:4]) + f"  (프로젝트: {root})",
    }}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass                                    # 터져도 도구를 막지 않는다 — 일이 멎는 것이 더 나쁘다
