"""색인을 다시 뽑는다 — 보통은 `go.py` 가 먼저 부른다.

**왜 있나.** 파일이 커지면 한 줄을 고치러 올 때마다 「그게 어디 있더라」 를 찾느라
여러 번 훑는데, 그 값이 고치는 값보다 커진다. 이름 하나로 `파일:줄` 을 바로 짚으면
그 훑기가 사라진다. 같은 까닭으로 「지금 고치는 자리는 어느 가이드를 읽고 어느 시험을
돌려야 하나」 도 여기서 센다.

**왜 손으로 안 쓰나.** 손으로 쓴 지도는 금방 틀리고, 틀린 지도는 없는 지도보다 나쁘다 —
없으면 찾아보기라도 하는데, 있으면 믿고 엉뚱한 데를 판다. 코드가 참이고 색인은 그림자다.

담는 것: 어디에 무엇이 있나(결과물의 파이썬 파일마다 docstring 첫 줄 · 줄 수 · `이름:줄`)
· 고친 파일 ↔ 읽을 가이드 · 가이드 차례 · 고친 파일 ↔ 돌릴 시험 · 골라 돌릴 시험 이름.
이 프로젝트에만 있는 것(신호 배선·설정 항목 등)은 `build` 에 절을 더해 넣을 것.

`--check` 는 쓰지 않고 낡았는지만 본다 (시험 「색인」 이 이 길로 부른다).
"""
from __future__ import annotations

import ast
import os
import re
import sys
import textwrap

EDIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # _<이름>_edit
ROOT = os.path.dirname(EDIT)                                            # 프로젝트 루트
_got = re.fullmatch(r"_(.+)_edit", os.path.basename(EDIT))
NAME = _got.group(1) if _got else ""
APP = os.path.join(ROOT, NAME)                                          # 결과물
OUT = os.path.join(EDIT, "_INDEX.md")
TESTS = os.path.join(EDIT, "tests", "check.py")

# 차례를 안 뽑는 문서 — 날짜순 기록·까닭 모음은 제목이 아니라 글자로 찾는 글이라,
# 차례를 뽑아 봐야 색인만 길어진다
NO_MANUAL = ("_INDEX.md", "_결정기록.md", "_이어하기.md", "_겪은문제.md")
SKIP_DIRS = {"__pycache__", ".git", ".venv", "venv", "node_modules", "build", "dist"}
WIDE = 92          # 줄 접는 너비
SUMMARY = 58       # 설명을 자르는 길이
LEAST = 2          # 가이드가 이만큼은 짚어야 그 파일의 가이드로 든다


def _first_line(doc: str) -> str:
    """설명은 첫 줄만 쓴다. 나머지는 '왜' 인데, 그건 코드에 가서 읽는다."""
    for line in (doc or "").strip().split("\n"):
        line = line.strip()
        if line:
            return line if len(line) <= SUMMARY else line[:SUMMARY - 1] + "…"
    return ""


def _files() -> list[str]:
    """결과물의 파이썬 파일 — 결과물 기준 상대 경로, 이름순."""
    found = []
    for base, dirs, names in os.walk(APP):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in names:
            if name.endswith(".py"):
                found.append(os.path.relpath(os.path.join(base, name), APP).replace(os.sep, "/"))
    return sorted(found)


def _parse(rel: str):
    with open(os.path.join(APP, rel), encoding="utf-8") as f:
        src = f.read()
    return src, ast.parse(src)


def _spots(names: list[tuple[str, int]], head: str, tag: str) -> list[str]:
    """`이름:줄 · 이름:줄` 을 너비에 맞춰 접는다.

    **접힌 줄에도 파일 이름을 붙인다.** 색인은 눈으로 읽기보다 `Grep` 으로 한 줄만
    건져 가는 일이 잦은데, 건진 줄이 어느 파일 것인지 안 말해 주면 다시 찾아 올라가야 한다.
    """
    if not names:
        return []
    body = " · ".join(f"{n}:{ln}" for n, ln in names)
    pad = tag + " " * (len(head) + 1)
    wrapped = textwrap.wrap(body, max(20, WIDE - len(pad)), break_long_words=False)
    return [f"{tag}{head} {wrapped[0]}"] + [pad + line for line in wrapped[1:]]


def _module(rel: str) -> list[str]:
    src, tree = _parse(rel)
    out = [f"### {NAME}/{rel} · {src.count(chr(10)) + 1:,}줄"]
    doc = _first_line(ast.get_docstring(tree) or "")
    if doc:
        out.append(doc)
    out.append("")
    tag = (rel[:-3] + " ").ljust(12)
    funcs, values = [], []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            note = _first_line(ast.get_docstring(node) or "")
            out.append(f"{tag}`{node.name}` L{node.lineno}" + (f" — {note}" if note else ""))
            ways = [(m.name, m.lineno) for m in node.body
                    if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and not (m.name.startswith("__") and m.name != "__init__")]
            out += _spots(ways, "   ", tag)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            funcs.append((node.name, node.lineno))
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            marks = node.targets if isinstance(node, ast.Assign) else [node.target]
            values += [(m.id, node.lineno) for m in marks
                       if isinstance(m, ast.Name) and m.id.isupper()]
    out += _spots(funcs, "함수", tag)
    out += _spots(values, "값", tag)
    out.append("")
    return out


def _owners() -> dict:
    """`{맨 바깥 이름: 그것이 사는 파일}` — 들여온 이름·가이드가 짚은 이름을 되짚는 표."""
    out = {}
    for rel in _files():
        try:
            _src, tree = _parse(rel)
        except (SyntaxError, UnicodeDecodeError):
            continue
        for node in tree.body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                out.setdefault(node.name, rel)
            elif isinstance(node, ast.Assign):
                for m in node.targets:
                    if isinstance(m, ast.Name) and m.id.isupper():
                        out.setdefault(m.id, rel)
    return out


def _module_file(dotted: str, files: set) -> str:
    """`<이름>.a.b` 또는 `a.b` → `a/b.py`·`a/b/__init__.py` (결과물 안에 있으면).

    시험은 루트에서 `from <이름>.a import b` 로도, 결과물 폴더를 경로에 넣고 `import a` 로도
    들여올 수 있다 — 둘 다 같은 파일로 되짚는다.
    """
    if dotted == NAME:
        return "__init__.py" if "__init__.py" in files else ""
    if dotted.startswith(NAME + "."):
        dotted = dotted[len(NAME) + 1:]
    path = dotted.replace(".", "/")
    for cand in (path + ".py", path + "/__init__.py"):
        if cand in files:
            return cand
    return ""


def _labels() -> list[tuple[str, str]]:
    """시험 `(함수 이름, 보이는 이름)` — `t_` 로 시작하는 함수, 보이는 이름은 docstring 첫 줄."""
    if not os.path.isfile(TESTS):
        return []
    with open(TESTS, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    return [(n.name, _first_line(ast.get_docstring(n) or "") or n.name)
            for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("t_")]


def test_owners() -> dict:
    """**고친 파일 ↔ 돌릴 시험** — 시험 함수 안에서 무엇을 들여오나로 가른다.

    손으로 묶으면 시험이 늘 때마다 한 줄씩 빠지고, 빠진 그 시험은 고친 파일을 돌려도
    안 돈다. **함수 밖(파일 맨 위)의 들여오기는 안 센다** — 거의 모든 시험이 함께 쓰므로
    세면 모든 파일에 모든 시험이 달린다.
    """
    if not os.path.isfile(TESTS):
        return {}
    with open(TESTS, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    label = dict(_labels())
    files = set(_files())
    owns = _owners()
    out: dict = {}
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or node.name not in label:
            continue
        hit = set()
        for inner in ast.walk(node):
            if isinstance(inner, ast.ImportFrom) and inner.module and not inner.level:
                home = _module_file(inner.module, files)
                for alias in inner.names:
                    whole = _module_file(f"{inner.module}.{alias.name}", files)
                    got = whole or owns.get(alias.name) or home
                    if got:
                        hit.add(got)
            elif isinstance(inner, ast.Import):
                for alias in inner.names:
                    got = _module_file(alias.name, files)
                    if got:
                        hit.add(got)
        for rel in hit:
            out.setdefault(rel, []).append(label[node.name])
    return out


def _guides() -> list[str]:
    return sorted(n for n in os.listdir(EDIT)
                  if n.startswith("_") and n.endswith(".md") and n not in NO_MANUAL)


def guide_owners() -> dict:
    """**고친 파일 ↔ 읽을 가이드** — 가이드가 백틱으로 짚은 이름을 사는 파일까지 되짚는다.

    가이드를 파트마다 가르면 「지금 고치는 자리는 어느 가이드를 읽나」 가 남는다. 손으로
    묶으면 가이드가 늘 때마다 빠지고, 빠진 가이드는 안 읽힌다. `LEAST` 번 넘게 짚은 것만
    든다 — 한 번 스친 이름까지 세면 모든 파일이 모든 가이드를 가리켜 고르는 뜻이 없어진다.
    """
    files = set(_files())
    owns = _owners()
    stems = {}
    for rel in files:
        stems.setdefault(rel.rsplit("/", 1)[-1][:-3], rel)
    name_re = re.compile(r"`([A-Za-z_][\w./]*)`")
    out: dict = {}
    for doc in _guides():
        with open(os.path.join(EDIT, doc), encoding="utf-8") as f:
            src = f.read()
        count: dict = {}
        for got in name_re.finditer(src):
            token = got.group(1)
            if token.endswith(".py"):
                rel = token.split(f"{NAME}/", 1)[-1]
                hits = [rel] if rel in files else []
            else:
                hits = [owns.get(b) or stems.get(b) for b in token.split(".")]
            for rel in {h for h in hits if h}:
                count[rel] = count.get(rel, 0) + 1
        for rel, n in count.items():
            if n >= LEAST:
                out.setdefault(rel, []).append((doc, n))
    for rel in out:
        out[rel].sort(key=lambda x: -x[1])
    return out


def _manual() -> list[str]:
    """가이드 차례 — 가이드 파일마다 `##`·`###` 제목과 줄. 코드 블록 안의 `#` 는 뺀다."""
    out = []
    for name in _guides():
        with open(os.path.join(EDIT, name), encoding="utf-8") as f:
            lines = f.read().split("\n")
        heads, fenced = [], False
        for no, line in enumerate(lines, 1):
            if line.startswith("```"):
                fenced = not fenced
            if fenced:
                continue
            got = re.match(r"^(#{2,3})\s+(.*)$", line)
            if got:
                heads.append(f"  {'  ' * (len(got.group(1)) - 2)}- L{no} {got.group(2).strip()}")
        out.append(f"- **{name}** ({len(lines):,}줄)")
        out += heads
    return out or ["(가이드 없음 — `_<파트>.md` 를 지으면 여기 든다)"]


def build() -> str:
    tool = f"_{NAME}_edit/tools"
    out = ["# 색인 — 자동 생성", "",
           f"**손으로 고치지 않는다.** 코드·가이드·시험을 고쳤으면 `python {tool}/go.py` 가 다시 뽑는다.",
           "시험 「색인」 이 낡았는지 지킨다. 찾는 이름이 있으면 이 파일을 `Grep` — `파일:줄` 이 바로 나온다.",
           "", "## 어디에 무엇이 있나", ""]
    files = _files()
    if not files:
        out += ["(결과물에 파이썬 파일이 아직 없음)", ""]
    for rel in files:
        try:
            out += _module(rel)
        except (SyntaxError, UnicodeDecodeError) as e:
            out += [f"### {NAME}/{rel}", f"(읽지 못함: {type(e).__name__})", ""]

    out += ["## 가이드 — 작업 파트마다 한 파일", "",
            "고치는 자리와 **상관있는 것만** 읽는다. 어느 파일을 열지는 아래 표가 센다.", "",
            "### 고친 파일 ↔ 읽을 가이드", "",
            "| 고친 파일 | 읽을 가이드 (짚은 횟수) |", "|---|---|"]
    owned = guide_owners()
    for rel in files:
        if owned.get(rel):
            out.append(f"| `{rel}` | " + " · ".join(f"**{d}**({n})" for d, n in owned[rel][:4]) + " |")
    out += ["", "### 가이드 차례", ""] + _manual()

    out += ["", "## 시험", "", "```",
            f"python {tool}/go.py <이름 조각>          이름에 그 조각이 든 시험만  ← 평소 이것",
            f"python {tool}/go.py --for <고친 파일>    그 파일에 달린 시험만",
            f"python {tool}/go.py --all                전부 — 사람이 시킬 때만",
            "```", "", "### 고친 파일 ↔ 돌릴 시험", "",
            "| 고친 파일 | 돌릴 시험 |", "|---|---|"]
    tests = test_owners()
    for rel in sorted(tests):
        out.append(f"| `{rel}` ({len(tests[rel])}) | " + " · ".join(tests[rel]) + " |")
    out += ["", "### 골라 돌릴 이름", ""]
    out += [f"- {shown}" + (f" (`{fn}`)" if shown != fn else "") for fn, shown in _labels()]
    out.append("")
    return "\n".join(out)


def main(argv: list[str]) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    fresh = build()
    if "--check" in argv:
        try:
            with open(OUT, encoding="utf-8") as f:
                have = f.read()
        except OSError:
            have = ""
        if have != fresh:
            print(f"_INDEX.md 가 낡았습니다 — python _{NAME}_edit/tools/go.py --index 를 돌리세요")
            return 1
        return 0
    with open(OUT, "w", encoding="utf-8", newline="") as f:   # 줄끝 \n 그대로 — 비교가 흔들리지 않게
        f.write(fresh)
    print(f"색인 다시 뽑음 — 파일 {len(_files())}개 · 가이드 {len(_guides())}개 · 시험 {len(_labels())}개")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
