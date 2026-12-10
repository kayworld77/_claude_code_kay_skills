# 승인 창이 뜨기 전에 막는 자 (PreToolUse · PowerShell/Bash).
#
# 허용 목록은 `python *` 맨 꼴만 받는다. 거기에 $env: 접두·파이프·2>&1·`;`·`&&`
# 를 붙이면 목록에 안 걸려 사람에게 승인 창이 뜬다. 기억에 적어 두고도 되풀이해서
# 밟았으므로, 규칙이 아니라 자로 막는다 — 여기서 거부하면 창이 뜨지 않고 Claude 에게
# 까닭만 돌아가 맨 꼴로 다시 쓴다.
#
# **python 을 부르는 명령만 본다.** 그 꼴은 늘 맨 꼴로 바꿀 길이 있다(인코딩은
# settings.json 의 env 가 주고, 걸러 보기는 Grep/Read 도구가 한다). 다른 명령까지
# 막으면 바꿀 길이 없는 것까지 막힌다.
import glob
import json
import os
import re
import sys

try:
    data = json.load(sys.stdin)
except Exception:
    sys.exit(0)

cmd = (data.get("tool_input") or {}).get("command") or ""
if not re.search(r"\bpython[w3]?(\.exe)?\b", cmd):
    sys.exit(0)

bad = []
if re.search(r"\$env:|PYTHONIOENCODING=|PYTHONUNBUFFERED=", cmd):
    bad.append("환경변수 접두 ($env:… / X=… — 인코딩은 settings.json env 가 이미 utf-8)")
if "2>&1" in cmd or "2>$null" in cmd or "2>/dev/null" in cmd:
    bad.append("출력 돌리기 (2>&1 등)")
# 따옴표 안까지 보지만 그것도 승인 창을 띄우므로 같이 막는다 (python -c "…;…").
if "|" in cmd:
    bad.append("파이프 (|)")
if ";" in cmd or "&&" in cmd:
    bad.append("여러 명령 잇기 (; / &&)")
if re.match(r"\s*cd\b", cmd):
    bad.append("cd 접두")

if not bad:
    sys.exit(0)

# 조각을 둘 자리는 그 프로젝트의 `_<이름>_edit/_tmp/` — 플러그인은 모든 프로젝트에 걸리므로
# 이름을 박지 않고 루트에서 찾는다. 공통 구조가 아닌 프로젝트면 일반 말로.
root = data.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or ""
edits = sorted(glob.glob(os.path.join(root, "_*_edit"))) if root else []
tmp = (os.path.basename(edits[0]) + "/_tmp/") if edits else "작업 폴더의 _tmp/"

reason = ("승인 창이 뜨는 꼴이라 막았습니다: " + " · ".join(bad) + ". "
          f"`python <파일> <인자>` 맨 꼴로 다시 던질 것 — 조각은 {tmp} 에 .py 로 "
          "Write 하고, 출력은 스크립트 안에서 파일로 쓰거나 그대로 받은 뒤 Grep/Read 도구로 볼 것.")
print(json.dumps({"hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": reason}}, ensure_ascii=False))
