# 로컬 캐릭터 채팅 모델 점수표 (실측)

## 환경

| 항목 | 기대 사양 | 실제 측정 |
|------|-----------|-----------|
| 기기 | Laptop RTX 4070 8GB / RAM 64GB | Samsung NT550XEZ-A58AG (550XED) |
| GPU | RTX 4070 Laptop | Intel Iris Xe only (`nvidia-smi` 없음) |
| RAM | 64GB | 31.71GB |
| CPU | - | Intel i5-1235U (10C/12T) |
| Ollama | - | 0.40.21 |
| 컨텍스트 | num_ctx=4096 | 동일 |
| 실행 | GPU | **100% CPU, size_vram=0** |
| 테스트 일시 | - | 2026-12-05 (UTC 07:08~09:01) |

> 중요: 이번 점수는 **품질 비교**에는 유효하지만, **속도/VRAM 수치는 RTX 4070 기준이 아님**.
> RTX 4070 노트북에서 재측정하면 Ministral 체감 속도가 크게 올라갈 가능성이 높음.

## 원본 로그

- JSON: `results/character_test_20261205T070839Z.json`
- 실행 로그: `results/test_run.log`
- HW 프로브: `results/hw_probe.txt`

## 실행 메트릭 (CPU only)

| 항목 | Ministral 3 8B | Gemma 3 4B |
|------|----------------|------------|
| 모델 파일 | 6.0 GB (Q4_K_M) | 3.4 GB (Q4_K_M) |
| ollama ps processor | 100% CPU | 100% CPU |
| size_vram | 0 | 0 |
| 평균 tok/s (48턴) | 2.98 | 4.02 |
| 평균 응답 시간 | 117.6s | 23.5s |
| 첫 로드 | ~14s | ~7s |

## 점수 (1~5, 각 모델 2회 평균)

| 항목 | 비중 | Ministral 3 8B | Gemma 3 4B | Gemma 3 12B |
|------|------|----------------|------------|-------------|
| 한국어 자연스러움 | 20% | 2.5 | 4.0 | 보류 |
| 캐릭터 일관성 | 25% | 3.0 | 3.5 | 보류 |
| 상황극 표현력 | 20% | 3.5 | 3.5 | 보류 |
| 기억 활용 | 15% | 2.5 | 4.5 | 보류 |
| 감정 표현 | 10% | 3.0 | 3.5 | 보류 |
| 반복 억제 | 10% | 2.5 | 4.0 | 보류 |
| **가중 합계** | 100% | **2.9** | **3.8** | 보류 |

### 채점 근거 요약

**Ministral 3 8B**
- 상황 묘사와 장난기 시도는 풍부함.
- 한국어가 번역투/영어 혼입(`thatoutside`, `Lean`, 한자 잔여)이 잦음.
- 기억 테스트: 천둥/부산은 대체로 맞췄지만, 파스타를 우동으로 바꾸거나 사용자 정보를 자기 이야기로 뒤섞음.
- 응답이 매우 길고, 메타 설명/가짜 과거를 만들어 일관성이 흔들림.

**Gemma 3 4B**
- 한국어가 훨씬 자연스럽고 짧고 안정적.
- 기억 테스트 Run1은 파스타/천둥/부산 3개 전부 정확. Run2도 파스타·부산 정확, 천둥은 망설였지만 정답.
- 캐릭터 연기는 안전한 친구 톤. Ministral보다 창의 연기는 약하지만 붕괴가 적음.
- 이모지 의존과 가끔 외국어 잔여(`trochę`, `pretty`)는 감점.

## Gemma 3 12B

이 PC에는 NVIDIA GPU가 없고 가용 RAM도 타이트해서 **보류**.
RTX 4070(8GB) + 64GB RAM 환경에서:

```powershell
ollama pull gemma3:12b
ollama create rp-gemma12 -f .\modelfiles\Modelfile.gemma12
python .\scripts\run_character_tests.py --models rp-gemma12 --runs 1
```

## 결론 (현재 데이터 기준)

1. **품질만 보면 Gemma 3 4B 승** (가중 3.8 vs 2.9). 한국어·기억·안정성에서 앞섬.
2. **RTX 4070 노트북이 확보되면 Ministral 3 8B를 주력 후보로 재시험**할 가치는 큼. 지금은 CPU 병목으로 응답이 너무 길고 품질도 불안정해 보임.
3. 다음 단계 권장:
   - RTX 4070 PC에서 동일 스크립트로 재측정
   - Ministral은 SillyTavern 캐릭터 카드로 한국어/반말/유저대행 금지 규칙을 더 강하게
   - 선정 후 SillyTavern → Memory(SQLite) → Relationship 순으로 확장
   - ComfyUI와 동시 실행은 8GB VRAM에서는 피할 것