# kay — Claude Code 새 프로젝트 짓기 스킬

빈 폴더에서 「첫 세팅」 이라고 말하면, 만들 것을 물어 폴더 이름을 추천하고 프로젝트 뼈대를 짓는 Claude Code 스킬(`/kay:new`).

```
<번호>_<이름>_work/      ← 프로젝트 루트 (지금 연 폴더)
├ CLAUDE.md · .gitignore · .gitattributes · .claude/settings.json
├ _<이름>_edit/          ← 기록 문서(_이어하기 · _결정기록) · _tmp/ · memory/
└ <이름>/                ← 결과물 — 이 폴더만 남에게 건네도 동작하게
```

## 설치

```
claude plugin marketplace add https://github.com/kayworld77/_claude_code_kay_skills.git
claude plugin install kay@kay-skills
```

새 세션을 열고 빈 폴더에서 「첫 세팅」 또는 `/kay:new`.

새 판 받기 — 둘 다 돌리고 새 세션 (첫 줄만으로는 설치판이 안 바뀜):

```
claude plugin marketplace update kay-skills
claude plugin update kay@kay-skills
```

## 전제

- 파이썬 — 뼈대 짓기·바로가기는 파이썬 스크립트
- 안내·문서는 한국어
- 바로가기(`.lnk`) 짓기는 Windows 만
- 지어지는 `.claude/settings.json` 은 `Edit`·`Write`·`python *` 를 묻지 않고 허용 — 원하지 않으면 지운 뒤 쓸 것

## 들어 있는 것

| 플러그인 | 자리 | 하는 일 |
|---|---|---|
| `kay` | `plugins/kay/skills/new/` | 새 프로젝트 짓기 — 이름 추천 · 폴더 뼈대 · 바로가기 |
| `kay-rules` | `plugins/kay-rules/rules.md` | 만든 사람의 작업 규칙 — 세션 시작·지운 뒤·컴팩트 뒤마다 넣음 |
| | `plugins/kay-rules/hooks/` | 질문마다 한글 규칙 덧붙임 · 한국어가 아닌 답 다시 쓰게 함 · 승인 창이 뜨는 python 명령 꼴 막음 · 프로젝트 밖을 가리키면 확인창 |
| | `CLAUDE.md` · `_kay_skills_edit/` | 이 저장소를 고칠 때의 규칙·기록 — 플러그인 동작과 무관 |

`kay-rules` 는 만든 사람의 방식(한글로만 답하기 등)이라 **설치하면 모든 세션에 걸린다.** 스킬만 쓰려면 `kay` 만 설치할 것.

## 만든 사람 PC

```
claude plugin install kay-rules@kay-skills
```

고친 것을 push 전에 시험할 때만 — 원본 폴더를 바로 읽음:

```
claude plugin marketplace add "<이 저장소를 받은 폴더>"
```
