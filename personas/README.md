# personas

캐릭터/페르소나 카드 보관 위치.

## 폴더

| 경로 | 용도 |
|------|------|
| `assistant/` | 기본 AI 비서 (지금: 아리아) |
| `examples/` | 테스트용 예시 (세리아 등) |
| `private/` | 비공개 롤플레이 라이브러리 (`characters` / `worlds` / `stories` / `sessions`) |

## SillyTavern에 넣는 법

1. PNG 캐릭터 카드를 `SillyTavern/data/default-user/characters/` 에 복사
2. SillyTavern에서 Characters 새로고침 후 선택

또는 UI에서 Import로 PNG 카드 불러오기.

## Private 롤플레이

```powershell
python .\scripts\private_chat.py --session last_trip_t10
```

상세: `private/README.md`