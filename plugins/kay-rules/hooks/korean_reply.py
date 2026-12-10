# 답이 끝나기 직전에 한국어인지 보는 자 (Stop).
#
# 「모든 답변은 한국어」 가 CLAUDE.md 에도 기억에도 있는데, 긴 판에서 영어 도구 설명·코드를
# 많이 읽고 나면 답이 통째로 영어로 나간 일이 되풀이됐다 (2026-11-12 사람이 짚음 —
# 「실수가 계속 반복되고 있음」). 다짐으로는 못 막으므로 자로 막는다:
# 한글이 모자라면 답을 끝내지 못하게 하고 까닭을 Claude 에게 돌려준다 — 한국어로 다시 쓴다.
#
# **세는 것은 글만이다.** 코드 묶음(```), 백틱 안 이름, 주소·경로는 영어가 당연하므로 뺀다.
# 짧은 답(영문자 40자 미만)은 안 본다 — 코드 이름 몇 개뿐인 한 줄 답을 막으면 안 된다.
# **한 번 돌려보낸 판(stop_hook_active)은 다시 막지 않는다** — 끝없이 돌지 않게.
import json
import re
import sys

try:
    data = json.load(sys.stdin)
except Exception:
    sys.exit(0)
if data.get("stop_hook_active"):
    sys.exit(0)

path = data.get("transcript_path") or ""
try:
    with open(path, encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh if line.strip()]
except Exception:
    sys.exit(0)


def texts(entry, kind):
    msg = entry.get("message") or {}
    body = msg.get("content")
    if isinstance(body, str):
        return [body] if kind == "text" else []
    out = []
    for part in body or []:
        if isinstance(part, dict) and part.get("type") == kind:
            out.append(part.get("text", "") if kind == "text" else part)
    return out


# 이번 판의 답 = 맨 끝에서 거슬러 올라가 **사람이 쓴 말**(도구 결과가 아닌 user)을 만날 때까지의
# assistant 글. 도구 사이에 쓴 짧은 말도 함께 센다.
said = []
for entry in reversed(rows):
    kind = entry.get("type")
    if kind == "user":
        if not texts(entry, "tool_result"):
            break
        continue
    if kind == "assistant":
        said[:0] = texts(entry, "text")
text = "\n".join(said)

text = re.sub(r"```.*?```", " ", text, flags=re.S)
text = re.sub(r"`[^`\n]*`", " ", text)
text = re.sub(r"\]\([^)]*\)", "]", text)              # 마크다운 링크 주소
text = re.sub(r"https?://\S+|[A-Za-z]:[\\/]\S+|\S+\.(py|md|json|log|txt|png)\b", " ", text)
hangul = len(re.findall(r"[가-힣]", text))
latin = len(re.findall(r"[A-Za-z]", text))
if latin < 40 or hangul >= latin * 0.6:
    sys.exit(0)

print(json.dumps({
    "decision": "block",
    "reason": (f"답이 한국어가 아닙니다 (한글 {hangul}자 · 영문자 {latin}자). 사람이 「한글로 적을 것」 을 "
               "여러 번 지시했다 — 방금 답을 **한국어로 다시 써서** 내놓을 것. 코드 이름은 백틱 안에만."),
}, ensure_ascii=False))
