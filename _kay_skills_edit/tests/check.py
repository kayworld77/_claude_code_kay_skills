"""플러그인 kay-rules (규칙 길이 · 훅 셋) · kay (스킬 new: 뼈대 짓기 · 바로가기) 시험.

python _kay_skills_edit/tests/check.py

스킬을 늘리면 그 스킬 시험을 여기에 더할 것. 시험이 짓는 것은 `_kay_skills_edit/_tmp/` 에서 짓고 지운다.
"""
import json
import os
import shutil
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

EDIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(EDIT)
P = os.path.join(REPO, "plugins", "kay-rules")              # 규칙·훅 플러그인 루트
K = os.path.join(REPO, "plugins", "kay")                    # 스킬 플러그인 루트
W = os.path.join(EDIT, "_tmp", "check")
shutil.rmtree(W, ignore_errors=True)
os.makedirs(W)
SC = os.path.join(K, "skills", "new", "scripts", "scaffold.py")
MK = os.path.join(K, "skills", "new", "scripts", "make_shortcut.py")
ok = True
count = 0


def run(args, stdin="", cwd=None, env=None):
    r = subprocess.run([sys.executable] + args, input=stdin, capture_output=True,
                       text=True, encoding="utf-8", cwd=cwd,
                       env={**os.environ, **env} if env else None)
    return r.returncode, r.stdout + r.stderr


def check(name, cond, note=""):
    global ok, count
    count += 1
    ok &= bool(cond)
    print(("통과 " if cond else "실패 ") + name + (f"\n    {note}" if note and not cond else ""))


# ── 공통 규칙
rules = open(os.path.join(P, "rules.md"), encoding="utf-8").read()
check(f"rules.md 1만 자 아래 ({len(rules)}자)", len(rules) < 10000)
c, out = run([os.path.join(P, "hooks", "rules.py")], "{}")
try:
    ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"]
except Exception:
    ctx = ""
check("rules.py 가 rules.md 를 그대로 넣음", c == 0 and ctx == rules, out[:200])

# ── 훅: 명령 꼴
proj = os.path.join(W, "1_Demo_work")
os.makedirs(os.path.join(proj, "_Demo_edit"))
c, out = run([os.path.join(P, "hooks", "plain_cmd.py")],
             json.dumps({"tool_input": {"command": "python x.py | grep a"}, "cwd": proj}))
check("plain_cmd 파이프 막음 · 그 프로젝트 _tmp 안내", '"deny"' in out and "_Demo_edit/_tmp/" in out, out[:300])
c, out = run([os.path.join(P, "hooks", "plain_cmd.py")], json.dumps({"tool_input": {"command": "python x.py"}}))
check("plain_cmd 맨 꼴 통과", c == 0 and not out.strip(), out)

# ── 훅: 프로젝트 밖이면 묻기
# 빈칸·괄호가 든 경로에서 잘못 묻던 일이 있었다 — 시험 폴더도 일부러 그런 이름으로
OP = os.path.join(P, "hooks", "outside_project.py")
PR = os.path.join(W, "(  My Work  )", "2_Demo_work")
SUB = os.path.join(PR, "plugins", "sub")
os.makedirs(SUB)
OTHER = os.path.join(W, "(  My Work  )", "other dir")


def asks(tool_input, cwd=PR):
    c, out = run([OP], json.dumps({"tool_input": tool_input, "cwd": cwd}), env={"CLAUDE_PROJECT_DIR": PR})
    return '"ask"' in out


msys = "/" + PR[0].lower() + PR[2:].replace("\\", "/")
check("outside 셸이 하위 폴더여도 루트 파일은 안 물음",
      not asks({"file_path": os.path.join(PR, "_rec.md")}, cwd=SUB))
check("outside 빈칸·괄호 든 따옴표 경로는 통째로 봄",
      not asks({"command": f'git -C "{PR}" status'}) and not asks({"command": f"ls '{msys}/x y'"}))
check("outside 하위 폴더에서 .. 로 루트 안은 안 물음", not asks({"command": "cat ../x.txt"}, cwd=SUB))
check("outside 진짜 밖은 물음 (따옴표 · 맨 · .. · 칸)",
      asks({"command": f'cat "{OTHER}\\a b.txt"'}) and asks({"command": "ls ../.."})
      and asks({"file_path": os.path.join(OTHER, "x")})
      and asks({"command": f"python -c \"open(r'{OTHER}')\""}))
check("outside URL·sed 는 안 물음", not asks({"command": "curl https://a.b/c ; sed 's/a/b/' x"}))

# ── 훅: 질문마다 한글 규칙
c, out = run([os.path.join(P, "hooks", "korean_prompt.py")], "{}")
try:
    ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"]
except Exception:
    ctx = ""
check("korean_prompt 질문마다 한글 규칙 넣음", c == 0 and ctx.startswith("[한글 규칙]"), out[:200])

# ── 훅: 한국어 답
tr = os.path.join(W, "t.jsonl")


def transcript(text):
    with open(tr, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"type": "user", "message": {"content": "질문"}}) + "\n")
        fh.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}) + "\n")
    return json.dumps({"transcript_path": tr})


c, out = run([os.path.join(P, "hooks", "korean_reply.py")],
             transcript("This answer is written entirely in English and should be blocked by the hook."))
check("korean_reply 영어 답 막음", '"block"' in out, out[:200])
c, out = run([os.path.join(P, "hooks", "korean_reply.py")],
             transcript("한국어로 쓴 답입니다. `scaffold.py` 와 `make_shortcut.py` 를 고쳤고 시험은 모두 통과했습니다."))
check("korean_reply 한국어 답 통과", c == 0 and not out.strip(), out)

# ── 스킬 new: 뼈대 짓기 (지금 연 폴더에)
R = os.path.join(W, "9_Test_App_work")
os.makedirs(os.path.join(R, ".git"))                        # 앱·git 이 먼저 만든 것은 있어도 됨
c, out = run([SC, ".", "Test_App", "--dry"], cwd=R)
check("scaffold 미리 보기는 안 씀", c == 0 and not os.path.exists(os.path.join(R, "CLAUDE.md")), out)
c, out = run([SC, ".", "Test_App", "--why", "시험"], cwd=R)
want = ["CLAUDE.md", ".gitignore", ".gitattributes", ".claude/settings.json",
        "_Test_App_edit/_이어하기.md", "_Test_App_edit/_결정기록.md", "_Test_App_edit/.gitignore",
        "_Test_App_edit/memory/읽어주세요.md", "_Test_App_edit/_tmp", "Test_App"]
miss = [w for w in want if not os.path.exists(os.path.join(R, w))]
check("scaffold 연 폴더에 바로 지음", c == 0 and not miss and not os.path.exists(os.path.join(R, "9_Test_App_work")),
      f"빠짐 {miss} · {out}")
check("이름 맞으면 알림 없음", "[알림]" not in out, out)
left = [f for dp, _d, fs in os.walk(R) if ".git" not in dp for f in fs
        if "@" in open(os.path.join(dp, f), encoding="utf-8").read()]
check("자리표 다 채움", not left, str(left))
claude = open(os.path.join(R, "CLAUDE.md"), encoding="utf-8").read()
check("루트 이름 = 연 폴더 이름", "9_Test_App_work/" in claude, claude)
c, out = run([SC, ".", "Test_App"], cwd=R)
check("다시 돌리면 겹침으로 멈춤", c == 1 and "이미 있는 파일" in out, out)
c, out = run([SC, ".", "테스트"], cwd=R)
check("한글 이름 거절", c == 2, out)
R2 = os.path.join(W, "temp")
os.makedirs(R2)
c, out = run([SC, ".", "Test_App"], cwd=R2)
check("임시 이름이면 바꾸라고 알림", c == 0 and "[알림]" in out, out)

# ── 스킬 new: 지은 프로젝트가 외부 스킬 없이 굴러감 — 색인·가이드 짝·고친 범위 시험
E = os.path.join(R, "_Test_App_edit")
for f in ("_공통가이드.md", "tools/index.py", "tools/go.py", "tests/check.py"):
    check(f"scaffold 가 {f} 지음", os.path.isfile(os.path.join(E, f)))
for sect in ("## 일은 색인부터", "## 시험은 고친 범위만", "## 설계 뼈대", "## 넘지 않는 선",
             "## 전에 겪은 문제", "### 가이드 — 작업 파트마다 한 파일"):
    check(f"템플릿 CLAUDE.md 에 「{sect[3:].strip()}」", sect in claude)
with open(os.path.join(R, "Test_App", "shrink.py"), "w", encoding="utf-8") as fh:
    fh.write('"""사진을 줄인다."""\n\n\ndef shrink(p):\n    return p\n\n\nclass Box:\n    def fit(self):\n        pass\n')
with open(os.path.join(E, "_줄이기.md"), "w", encoding="utf-8") as fh:
    fh.write("# 줄이기\n\n## 크기\n\n`shrink` 가 줄이고 `Box.fit` 이 맞춘다.\n")
tests_py = os.path.join(E, "tests", "check.py")
body = open(tests_py, encoding="utf-8").read()
mark = "# ---------------------------------------------------------------- 여기 아래에 시험을 더할 것\n"
body = body.replace(mark, mark + '\n\ndef t_shrink():\n    """줄이기"""\n    from Test_App.shrink import shrink\n'
                    "    assert shrink(1) == 1\n")
with open(tests_py, "w", encoding="utf-8", newline="") as fh:
    fh.write(body)
GO = os.path.join(E, "tools", "go.py")
c, out = run([GO, "--for", "Test_App/shrink.py"], cwd=R)
check("go.py --for 가 그 파일 시험만 돌림", c == 0 and "통과  줄이기" in out and "돈 시험 2개" in out, out)
idx = open(os.path.join(E, "_INDEX.md"), encoding="utf-8").read()
check("색인에 이름:줄 · 가이드 짝 · 시험 짝",
      "shrink:4" in idx and "| `shrink.py` | **_줄이기.md**(2) |" in idx and "| `shrink.py` (1) | 줄이기 |" in idx, idx)
c, out = run([GO, "없는조각"], cwd=R)
check("go.py 고른 것이 없으면 늘 끼우는 시험만", c == 0 and "돈 시험 1개" in out, out)
with open(os.path.join(R, "Test_App", "shrink.py"), "a", encoding="utf-8") as fh:
    fh.write("\n\ndef grow(p):\n    return p\n")
c, out = run([tests_py, "색인"], cwd=R)
check("색인이 낡으면 시험이 잡음", c == 1 and "낡았습니다" in out, out)
check("공통 규칙에 프로젝트 규칙을 다시 적지 않음",
      "「내용 정리」 — " not in rules and "## 손질하는 방식" not in rules and "## 일은 색인부터" not in rules)

# ── 스킬 new: 바로가기
bat = os.path.join(R, "Test_App", "Start Test.bat")
open(bat, "w").write("@echo off\n")
c, out = run([MK, bat])
check("바로가기 지음", c == 0 and os.path.isfile(os.path.join(R, "Test_App", "Test App.lnk")), out)

def scan(top, words, skip=()):
    hits = []
    for dp, ds, fs in os.walk(top):
        ds[:] = [d for d in ds if d not in (".git", "_tmp")]
        for f in fs:
            p = os.path.join(dp, f)
            if p in skip:
                continue
            body = open(p, encoding="utf-8", errors="replace").read()
            hits += [f"{os.path.relpath(p, top)}: {w}" for w in words if w in body]
    return hits


# ── 공개판(kay): 스킬만 · 혼자 섬
check("kay 가 규칙에 기대지 않음", not scan(K, ["rules.md", "kay-rules"]), str(scan(K, ["rules.md", "kay-rules"])))
check("kay 에 훅·규칙 없음", not os.path.exists(os.path.join(K, "hooks")) and not os.path.exists(os.path.join(K, "rules.md")))

# ── 공개 저장소 전체: 개인 이름·경로 없음
# 개인 프로젝트 이름·폴더 경로가 예시·기록으로 섞여 들어온 적이 있다. 낱말 목록은 그 낱말 자체라
# git 에서 빠지는 private_words.txt 에 둔다 — 없는 PC 에서는 이 시험을 건너뛴다
PW = os.path.join(EDIT, "private_words.txt")
if os.path.isfile(PW):
    words = [w.strip() for w in open(PW, encoding="utf-8") if w.strip() and not w.startswith("#")]
    # 올라갈 파일만 — git 에서 빠지는 로컬 설정(.claude/settings.local.json 등)은 개인 경로가 있어도 됨
    listed = subprocess.run(["git", "-C", REPO, "ls-files", "--cached", "--others", "--exclude-standard"],
                            capture_output=True, text=True, encoding="utf-8").stdout.split("\n")
    hits = []
    for rel in filter(None, listed):
        p = os.path.join(REPO, rel)
        if os.path.normcase(p) == os.path.normcase(PW) or not os.path.isfile(p):
            continue
        body = open(p, encoding="utf-8", errors="replace").read()
        hits += [f"{rel}: {w}" for w in words if w in body]
    check(f"저장소에 개인 이름·경로 없음 (낱말 {len(words)}개)", not hits, str(hits))
else:
    print("건너뜀 저장소 개인 이름 검사 — private_words.txt 없음")

shutil.rmtree(W, ignore_errors=True)
print(f"{'모두 통과' if ok else '실패 있음'} — {count}개")
sys.exit(0 if ok else 1)
