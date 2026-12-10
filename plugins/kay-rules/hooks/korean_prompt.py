# 질문마다 「모든 글은 한글로」 를 덧붙이는 자 (UserPromptSubmit).
#
# 공통 규칙(rules.md)은 세션 시작에 한 번 들어가 대화가 길어지면 묻힌다. 도구 앞 한 줄 설명·작업
# 목록이 영어로 나간 일이 여러 번 있어, 질문마다 짧게 다시 일러 둔다. 답을 다 쓴 뒤 막는 것은
# korean_reply.py(Stop) 몫 — 여기는 쓰기 전에 미리 거는 쪽.
import json
import sys

RULE = (
    "[한글 규칙] 사용자에게 보이는 모든 글은 한글로 쓴다. 도구를 부르기 직전의 짧은 한 줄 설명, "
    "작업 목록 항목, 마무리 요약·질문·버튼 이름까지 예외 없다. 코드·파일 이름·경로·명령어만 원래 표기대로 둔다."
)

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                         "additionalContext": RULE}}, ensure_ascii=False))
