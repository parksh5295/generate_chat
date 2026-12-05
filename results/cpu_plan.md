# Iris Xe / CPU 로컬 캐릭터 채팅 계획

## 확정 사양

| 항목 | 값 |
|------|-----|
| 기기 | Samsung NT550XEZ-A58AG (550XED) |
| CPU | 12th Gen Intel Core i5-1235U (10C / 12T) |
| GPU | Intel Iris Xe (내장, CUDA 없음) |
| RAM | ~31.71 GB |
| Ollama | 0.40.21 |

NVIDIA 가속 없음. LLM은 CPU 추론, 이미지는 사전 제작 라이브러리 우선.

## 기능 범위

| 기능 | 방침 |
|------|------|
| 로컬 LLM 채팅 | Gemma 3 4B 주력, 1B 비교 |
| SillyTavern | 캐릭터 UI |
| SQLite 장기 기억 | 구현 |
| 호감도·관계 | Python 로직 |
| 상황극 | 소형 모델 품질로 진행 |
| 신규 이미지 생성 | 보류 (SDXL/ComfyUI 설치 비권장) |
| 표정 전환 | 미리 준비한 이미지 스위칭 |

## 모델

1. **주력**: `gemma3:4b` / `rp-gemma` — num_ctx **2048**
2. **경량 비교**: `gemma3:1b` / `rp-gemma1b` — 속도·RAM 측정
3. **후순위 실험**: `ministral-3:8b` — 주력 아님

## 스택 순서

1. Ollama + Gemma 3 4B/1B 속도 확정
2. SillyTavern 연결
3. SQLite Memory Manager
4. Relationship Manager
5. 캐릭터 이미지 라이브러리 (표정/상황)