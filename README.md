# generate_chat — 로컬 텍스트 채팅 파이프라인

Iris Xe + CPU / Ollama `rp-gemma` (Gemma 3 4B)

## 두 가지 사용법

### 1) SillyTavern UI (아리아 비서)

SillyTavern은 이 레포에 포함되지 않습니다. 공식 저장소에서 따로 clone하세요 (AGPL-3.0).

```powershell
git clone https://github.com/SillyTavern/SillyTavern.git
.\Start_SillyTavern.bat
```

http://127.0.0.1:8000/ → 캐릭터 **아리아**

### 2) 세션 채팅 (권장 워크플로)
- 퍼블릭 비서: `personas/aria/` (레거시 persona 폴더)
- 비공개 롤플레이: `personas/private/{characters,worlds,stories,sessions}/`

```powershell
python .\scripts\new_character.py my_char
python .\scripts\new_world.py my_world
python .\scripts\new_story.py my_story --world my_world --character my_char
python .\scripts\new_session.py my_session --story my_story
python .\scripts\private_chat.py --session my_session
# 예시
python .\scripts\private_chat.py --session last_trip_t10
```

## 파이프라인 (이미 연결됨)

```
character.md (+ story override)
  + world.md
  + story.md / cast/user.md
  + session state.json            ← 사용자 행동 기록·반영 훅
  + session data/memory.db        ← 장기 기억 (세션 분리)
  + session data/relationship.db  ← 호감/신뢰 골격
  → Ollama (rp-gemma)
```

| 단계 | 상태 |
|------|------|
| Character/World/Story/Session 조합 채팅 | 가능 |
| 세계 상태 기록/주입 | 파이프라인 연결됨 (기본 훅) |
| 장기 기억 | 세션별 분리 |
| 관계 수치 | 파이프라인 연결됨 (간단 규칙) |
| 이미지 생성 | 아직 없음 |

## Private git
`personas/private/` 는 메인 GitHub repo에서 ignore 되고, **별도 git repo**로 관리합니다.

```powershell
cd personas\private
git remote add origin <your-private-repo-url>
git push -u origin main
```
