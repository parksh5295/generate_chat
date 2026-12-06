# generate_chat — 개인용 롤플레이 엔진

노트북에서 실행하는 **데스크톱/CLI** 앱입니다. 서버·웹 배포·Docker는 범위 밖입니다.  
AI 응답만 무료 클라우드 API(Gemini / OpenRouter)로 생성하고, 캐릭터·스토리·기억은 로컬에 둡니다.

## 빠른 시작 (Gemini)

1. [Google AI Studio](https://aistudio.google.com/apikey)에서 API 키 발급  
2. `.env.example` → `.env` 복사 후 `GEMINI_API_KEY=` 입력  
3. 채팅:

```powershell
cd C:\generate_chat
python .\scripts\private_chat.py --session last_trip_t10 --provider gemini
```

`You>`에 `t10m` / `t10n` / `t10` 단축어 사용.

### 다른 provider

```powershell
# OpenRouter 무료 모델 비교 (중국계 Qwen/DeepSeek/GLM 제외)
python .\scripts\private_chat.py --session last_trip_t10 --provider openrouter --model google/gemma-2-9b-it:free

# 로컬 Ollama (선택, GPU 없어도 가능하나 품질·속도 제한)
python .\scripts\private_chat.py --session last_trip_t10 --provider ollama --model rp-gemma
```

## 구조

```
Character / World / Story / Session  (JSON + md, 로컬)
        ↓
Roleplay Engine (prompt · memory · reaction rules)
        ↓
LLM Provider Manager  →  Gemini | OpenRouter | Ollama
```

| 경로 | 역할 |
|------|------|
| `src/llm/` | Provider Manager, Gemini/OpenRouter/Ollama |
| `src/pipeline/` | 세션 채팅·포맷·state |
| `personas/private/` | 비공개 캐릭터·월드·스토리·세션 (별도 private git) |
| `.env` | API 키 (커밋 금지) |

## 세션 만들기

```powershell
python .\scripts\new_character.py my_char
python .\scripts\new_world.py my_world
python .\scripts\new_story.py my_story --world my_world --character my_char
python .\scripts\new_session.py my_session --story my_story
python .\scripts\private_chat.py --session my_session --provider gemini
```

## 설계 원칙

- **서버 없음** — 프로그램은 노트북에서만 실행
- **데이터 로컬** — SQLite/JSON; API에는 필요한 문맥만 전송
- **모델 교체 가능** — Character/Story 코드는 provider와 분리
- **무료 티어 주의** — Gemini 무료 등급은 입출력이 제품 개선에 사용될 수 있음

## SillyTavern (선택)

포함하지 않습니다. 필요하면 공식 레포에서 clone:

```powershell
git clone https://github.com/SillyTavern/SillyTavern.git
.\Start_SillyTavern.bat
```

## 다음 (미구현)

- PySide6 데스크톱 UI
- Reaction Controller 고도화
- Context Builder 강화
