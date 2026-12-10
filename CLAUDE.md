# 작업 규칙

대상: **목록 `kay-skills`** — 플러그인 둘. `kay` = 스킬(공개용) · `kay-rules` = 모든 프로젝트에 거는 공통 규칙·훅(내 방식). GitHub 에서 받아 씀

공통 규칙(`plugins/kay-rules/rules.md`)은 플러그인이 세션마다 넣는다 — 여기는 **이 저장소를 고칠 때만** 걸리는 것.
새 방에서 「이어서」 를 들으면 `_kay_skills_edit/_이어하기.md` → `_결정기록.md` 열린 물음 순으로 읽을 것.

## 폴더 구조

```
_claude_code_kay_skills/      ← 루트 = 마켓. 세션·셸은 여기
├ .claude-plugin/            ← marketplace.json (목록 kay-skills → 플러그인 둘)
├ plugins/
│ ├ kay/                     ← 공개용 — 스킬만
│ │ ├ .claude-plugin/plugin.json
│ │ └ skills/<이름>/          ← SKILL.md · scripts/ · templates/  → /kay:<이름>
│ └ kay-rules/               ← 내 방식 — 공통 규칙·훅
│   ├ .claude-plugin/plugin.json
│   ├ rules.md               ← 모든 프로젝트에 들어감
│   └ hooks/                 ← hooks.json + 훅 스크립트
├ CLAUDE.md · README.md
└ _kay_skills_edit/          ← 기록 · tests/ · _tmp/ (플러그인 동작과 무관)
```

- 결과물 폴더를 따로 두지 않음 — 플러그인 꼴이 각 루트에 `.claude-plugin/`·`skills/`·`hooks/` 를 요구
- 개인 것 없음 — 공개 저장소

## 고칠 때

- **`kay` 는 남이 받는 것 — 혼자 서게.** `rules.md`·`kay-rules` 에 기대지 말 것 · 개인 프로젝트 이름을 예시로 쓰지 말 것 (`Photo_Renamer` 같은 일반 이름) — 시험이 잼
- **공통 규칙은 `rules.md` 에만.** 사용자 `CLAUDE.md`(C)·이 파일에 적지 말 것
- **프로젝트마다 지킬 작업 규칙은 `plugins/kay/skills/new/templates/CLAUDE.md` 에** (근거는 같은 곳 `_공통가이드.md`) — `rules.md` 에는 여러 프로젝트에 걸리는 것만. 두 곳에 같은 것을 적지 말 것
- `rules.md` 는 1만 자 아래 — 넘으면 앞 2천 자 미리보기만 들어감 (시험이 잼)
- 스킬 하나 = `plugins/kay/skills/<이름>/` 한 폴더. 스크립트·템플릿은 그 안에 — 본문에서는 `${CLAUDE_PLUGIN_ROOT}/skills/<이름>/…` 로 부름
- 스킬 이름은 짧게 — 부르는 이름이 `/kay:<이름>`. Claude Code 기본 명령(`/init` 등)과 헷갈리지 않게
- 스킬 설명(`description`)에 사람이 실제로 할 말을 넣을 것 — 말만으로 걸리게 (예 「첫 세팅」)
- 훅은 `plugins/kay-rules/hooks/hooks.json` 에 exec 꼴(`"command": "python", "args": [...]`) — 경로에 빈칸이 있어도 안전
- `version` 은 비워 둠 — 커밋마다 새것으로 받게 (적으면 숫자를 올릴 때만 받음)
- 플러그인·목록·폴더 이름을 바꾸면 저장소 전체를 grep 해 함께 고칠 것

## 시험

```
python _kay_skills_edit/tests/check.py
claude plugin validate .
```

- 고친 뒤 둘 다. `validate` 경고(플러그인마다 version·author 없음)는 일부러
- 스킬을 늘리면 그 스킬 시험을 `check.py` 에 더할 것
- 반영: 커밋 → push → 쓰는 PC 에서 `claude plugin marketplace update kay-skills` → `claude plugin update kay@kay-skills` · `claude plugin update kay-rules@kay-skills` → 새 세션 (목록만 고치면 설치판은 그대로). push 전 시험은 README 「원본 폴더를 바로 읽음」
- 커밋·push 는 사람이
