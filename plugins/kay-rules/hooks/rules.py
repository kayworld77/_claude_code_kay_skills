# 공통 규칙(rules.md)을 판에 넣는 자 (SessionStart).
#
# 플러그인은 CLAUDE.md 를 직접 실을 수 없다. 그래서 세션이 열릴 때·지운 뒤·컴팩트한 뒤마다
# 이 플러그인의 rules.md 를 읽어 맥락으로 넣는다 — 원본이 저장소 하나라 PC 가 바뀌어도
# 플러그인만 깔면 같은 규칙이 걸린다 (C 의 사용자 CLAUDE.md 는 포맷하면 사라짐).
#
# 이름이 CLAUDE.md 가 아닌 까닭: 이 저장소를 프로젝트로 열고 스킬을 늘릴 때 루트 CLAUDE.md 는
# 「이 저장소에서 일하는 규칙」 자리다. 공통 규칙이 거기 있으면 훅과 프로젝트 규칙으로 두 번 읽힌다.
import json
import os
import sys

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    with open(os.path.join(here, "rules.md"), encoding="utf-8") as fh:
        rules = fh.read()
except OSError:
    sys.exit(0)

print(json.dumps({"hookSpecificOutput": {
    "hookEventName": "SessionStart",
    "additionalContext": rules}}, ensure_ascii=False))
