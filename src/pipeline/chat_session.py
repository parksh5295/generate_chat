"""Session-based chat pipeline: Character + World + Story + Session → LLM provider."""
from __future__ import annotations

import copy
import re

from src.llm.provider_manager import ProviderManager
from src.memory_manager import MemoryManager
from src.relationship_manager import RelationshipManager
from src.pipeline.prompt_assembler import PromptAssembler
from src.pipeline.response_format import (
    extract_narrative,
    format_story_reply,
    looks_like_format_echo,
)

_SECRET_MARKERS = ("종양", "역형성", "핍지교종", "Grade III", "뇌종양", "진단서")

# 명시적 시간 점프 (미래 희망 「내일 아침…」과 구분)
_TIME_JUMP = (
    "다음 날 아침",
    "다음날 아침",
    "다음 날 오전",
    "다음날 오전",
    "이튿날",
    "다음날",
    "다음 날",
    "아침이 되",
    "날이 밝",
    "해가 뜨",
    "아침이 오고",
)
# 외출·주간 활동 문맥
_DAY_OUT = (
    "구시가",
    "구시가지",
    "밖으로 나와",
    "밖으로 나가",
    "거리로 나와",
    "거리로 나가",
    "함께 걷",
    "나란히 걷",
    "산책",
    "외출",
    "점심",
    "브런치",
    "카페",
    "성벽",
    "무제크",
    "일정",
    "목적지",
)
# 밤·실내 잔류 문맥 (점수 감점)
_NIGHT_STAY = (
    "쇼파",
    "소파",
    "침대",
    "이불",
    "목욕가운",
    "잠든",
    "잠들",
    "깊은 잠",
    "호텔 302",
    "302호",
)

# 세진 행동으로 읽히는 서술 (혜성 대사와 한 줄에 붙으면 화자 혼선)
_SEJIN_ACT = (
    r"사진을\s*꺼내",
    r"꺼내어\s*혜성",
    r"혜성에게\s*건네",
    r"건넨다",
    r"내민다",
    r"주머니에서",
    r"지갑에서",
    r"가방에서",
)
_HYE_DIALOGUE_HINT = (
    r"다음\s*목적지\s*\.\.\.",
    r"미안,?\s*잘\s*기억이",
    r"잘\s*기억이",
)


class ChatSession:
    def __init__(
        self,
        session_id: str,
        *,
        provider: str = "gemini",
        model: str | None = None,
        use_memory: bool = True,
        save_memory: bool = False,
        use_world: bool = True,
        persist_world: bool = False,
        use_relationship: bool = True,
    ) -> None:
        self.session_id = session_id
        assembled = PromptAssembler().load_session(session_id)
        self.assembled = assembled
        self.dir = assembled.session_dir
        self.system_base = assembled.system_prompt
        self.user_display_name = assembled.user_display_name or "사용자"

        data_dir = self.dir / "data"
        data_dir.mkdir(parents=True, exist_ok=True)

        self.world = assembled.state if use_world else None
        self.persist_world = persist_world
        self.memory = MemoryManager(data_dir / "memory.db") if use_memory else None
        self.save_memory = save_memory
        self.relationship = (
            RelationshipManager(data_dir / "relationship.db") if use_relationship else None
        )
        self.llm = ProviderManager(provider=provider, model=model)
        self.provider = self.llm.provider
        self.model = self.llm.model
        self.history: list[dict[str, str]] = []

    def _state_dict(self) -> dict:
        if not self.world:
            return {}
        return dict(self.world.state or {})

    @staticmethod
    def _has_day_scene(text: str) -> bool:
        """밤→낮/외출 국면이 입력에 포함되는지 휴리스틱으로 판단.

        완전한 문맥 이해는 아님. 다만 「다음 날 아침」 고정 문구에만 의존하지 않는다.
        「내일 아침 … 마주할 수 있을까」처럼 밤의 희망만 있는 경우는 제외한다.
        """
        raw = text or ""
        if not raw.strip():
            return False

        # 미래 희망만 있는 패턴은 점프가 아님
        hope_only = bool(
            re.search(r"내일\s*아침.{0,40}(마주|볼\s*수|아무\s*일)", raw)
            or re.search(r"내일까지만", raw)
        )

        score = 0
        if any(m in raw for m in _TIME_JUMP):
            score += 3
        # 「아침」단독은 약하게 (희망 문장과 겹침)
        if "아침" in raw and not hope_only:
            score += 1
        day_hits = sum(1 for m in _DAY_OUT if m in raw)
        score += min(day_hits, 4)
        # 세진이 일정/목적지를 말하는 낮 장면 신호
        if re.search(r"세진\s*[:：｜].{0,20}(점심|목적지|가자|출발)", raw):
            score += 2
        # 밤 장면과 낮 장면이 한 입력에 같이 있으면, 낮 신호가 있으면 종결은 낮으로
        if day_hits >= 2 and any(m in raw for m in _TIME_JUMP):
            return True
        if day_hits >= 3 and score >= 4:
            return True
        if hope_only and day_hits < 2 and not any(m in raw for m in _TIME_JUMP):
            return False
        return score >= 4 and day_hits >= 2

    def _base_asleep(self) -> bool:
        st = self._state_dict()
        flags = st.get("flags") or {}
        sejin = (st.get("character_states") or {}).get("han_sejin") or {}
        if flags.get("sejin_asleep") is True:
            return True
        if sejin.get("aware") is False:
            return True
        return sejin.get("mood") == "asleep"

    def _effective_asleep(self, user_text: str) -> bool:
        # 입력 종결 국면이 낮/외출이면 기상
        if self._has_day_scene(user_text):
            return False
        return self._base_asleep()

    def _format_state(self, user_text: str) -> dict:
        st = copy.deepcopy(self._state_dict())
        if not self._has_day_scene(user_text):
            return st
        st["location"] = "스위스 루체른, 구시가 거리"
        st["time"] = "2025.10.18 토, 아침 — 구시가 산책"
        flags = dict(st.get("flags") or {})
        flags["sejin_asleep"] = False
        flags["hyeseong_awake"] = True
        flags["both_asleep"] = False
        st["flags"] = flags
        st["character_states"] = {
            "han_sejin": {
                "outfit": "그레이 모직 코트, 아이보리 목폴라, 슬랙스, 무광 브라운 로퍼",
                "mood": "dry_focused",
                "aware": True,
                "position": "구시가 거리, 혜성과 나란히 걷거나 앞서 일정 확인",
            },
            "user": {
                "outfit": "베이지색 트렌치코트, 얇은 니트, 정장 바지, 단화",
                "mood": "fatigued_foggy",
                "position": "구시가 거리, 세진과 동행",
            },
        }
        st["npcs"] = {
            "한세진": "외출복. 구시가에서 일정(무제크 성벽)을 먼저 확인하는 중.",
            "이혜성": "외출복. 기억·컨디션이 흐릿함. 종양 사실은 혼자만 앎.",
        }
        return st

    def _system_message(self, user_text: str) -> str:
        parts = [self.system_base]
        # INFO뿐 아니라 모델 입력에도 덮어쓴 state를 넣는다 (밤 잠듦 JSON 충돌 방지)
        if self.world:
            parts.append(self.world.as_prompt_block(self._format_state(user_text)))
        if self.relationship:
            parts.append(self.relationship.to_prompt_block())
        if self.memory:
            hits = self.memory.search(user_text, limit=5)
            if hits:
                mem_lines = ["- (" + h.kind + ") " + h.content for h in hits]
                parts.append("[memory]\n" + "\n".join(mem_lines))

        parts.append(
            "[style_hard]\n"
            "- 나레이션 본문 6~12문장(필수). 대사만 짧게.\n"
            "- 세진 대사 = 입력의 `세진:`/`세진｜` 줄만. 그 외 대사는 이혜성.\n"
            "- 화자·행동을 한 줄에 섞지 말 것. 대사 줄 / 행동 줄 / 나레이션 줄을 분리.\n"
            "- 종양/병/약/예후 = 세진 비인지. 세진이 떠올리거나 말하면 실패.\n"
            "- `[장면…]` 지시문·헤더·INFO를 본문에 다시 쓰지 말 것.\n"
            "- 입력에 이미 있는 `세진:` 대사를 그대로 반복하지 말 것. 그 다음 반응만 쓸 것."
        )

        if self._has_day_scene(user_text):
            parts.append(
                "[scene_phases]\n"
                "입력에 밤→낮/외출 국면이 함께 있다(또는 낮 장면이다).\n"
                "- 밤·호텔 구간이 있으면: 그 구간에서 세진은 잠듦·인지 없음. "
                "혜성 독백·종양은 혜성만의 것.\n"
                "- 낮·구시가·산책·점심/목적지 구간: 세진 기상·동행.\n"
                "[speaker_lock]\n"
                "BAD 예 (절대 금지):\n"
                "다음 목적지...? 미안, 잘 기억이, 2016년 여름… 사진을 꺼내어 혜성에게 건넨다.\n"
                "→ 혜성 대사 + 세진 행동이 한 줄. 실패.\n"
                "GOOD 예:\n"
                "다음 목적지...? 미안, 잘 기억이,\n"
                "세진은 말없이 지갑에서 낡은 사진을 꺼내 혜성에게 건넨다.\n"
                "「그땐 아직… 아무것도 몰랐겠지.」\n"
                "규칙: `세진:` 없는 대사는 혜성 전용 줄. 세진 행동·세진 속말은 다음 줄부터, "
                "주어를 세진으로 명시. 턴 종결은 낮/외출. 나레이션 6~12문장."
            )
        elif self._effective_asleep(user_text):
            parts.append(
                "[hard_constraint]\n"
                "지금 한세진은 소파에서 깊이 잠들어 있다(aware=false).\n"
                "사용자 입력의 통증·행동·독백·종양 언급은 이혜성(침대)의 것이다.\n"
                "세진은 인지·대사·반응 없음. 소설 본문 6~12문장. 헤더/INFO 금지."
            )
        return "\n\n".join(parts)

    def _tag_user(self, user_text: str) -> str:
        uname = self.user_display_name
        tips = [
            f"아래는 사용자({uname})의 입력이다.",
            "한세진의 행동·대사가 아니다.",
            "세진 대사로 확정된 줄만 `세진:`/`세진｜` 이다.",
            "그 외 따옴표·독백은 사용자.",
            "종양 등 비밀은 세진이 모른다.",
            "대사 줄과 행동 줄을 붙이지 말 것.",
        ]
        if self._has_day_scene(user_text):
            tips.append("입력 종결 국면은 낮/외출(세진 기상). 문맥상 시간·장소 전환을 따를 것.")
        elif self._effective_asleep(user_text):
            tips.append("현재 세진은 잠듦. *행동*·독백은 사용자만의 것.")
        return f"[USER / {uname}]\n" + " ".join(tips) + "\n\n" + user_text

    def _generate(self, system: str, tagged_user: str, *, correction: str = "") -> str:
        messages = [{"role": "system", "content": system}]
        if not correction:
            messages.extend(self.history[-12:])
        content = tagged_user
        if correction:
            content = tagged_user + "\n\n[correction]\n" + correction
        messages.append({"role": "user", "content": content})
        result = self.llm.chat(messages)
        return (result.get("content") or "").strip()

    @staticmethod
    def _speaker_mashup(text: str) -> bool:
        """혜성 대사 조각과 세진 행동이 한 줄/한 호흡에 붙었는지."""
        raw = text or ""
        if not raw.strip():
            return False
        # 한 줄에 혜성 대사 힌트 + 세진 행동
        for line in raw.splitlines():
            s = line.strip()
            if not s or s.startswith("세진:") or s.startswith("세진｜"):
                continue
            has_hye = any(re.search(p, s) for p in _HYE_DIALOGUE_HINT)
            has_act = any(re.search(p, s) for p in _SEJIN_ACT)
            if has_hye and has_act:
                return True
            # 미완 대사 콤마/말줄임 직후 세진 행동
            if re.search(
                r"(기억이|미안)[^.!?\n]{0,40}(사진을\s*꺼내|건넨다|혜성에게)",
                s,
            ):
                return True
        # 줄바꿈 없어도 본문 전체에서 같은 패턴
        flat = re.sub(r"\s+", " ", raw)
        if re.search(
            r"(다음\s*목적지\s*\.\.\.|미안,?\s*잘\s*기억이).{0,80}"
            r"(사진을\s*꺼내|꺼내어\s*혜성|혜성에게\s*건네|건넨다)",
            flat,
        ):
            return True
        return False

    def _needs_retry(self, user_text: str, assistant: str) -> bool:
        if looks_like_format_echo(assistant):
            return True
        if self._speaker_mashup(assistant):
            return True
        # 비밀을 세진이 아는 듯한 서술
        if any(s in assistant for s in _SECRET_MARKERS) and (
            "세진" in assistant or "나는" in assistant or "내가" in assistant
        ):
            return True
        # 너무 짧은 본문
        narrative = extract_narrative(assistant)
        sentences = [s for s in re.split(r"(?<=[.!?…。])\s+|\n+", narrative) if s.strip()]
        if len(sentences) < 4 and len(narrative) < 180:
            return True
        # 잠든 밤-only 인데 세진이 발목/독백을 가로챔
        if self._effective_asleep(user_text) and ("발목" in assistant) and ("세진" in assistant):
            return True
        return False

    @staticmethod
    def _split_speaker_mashup(text: str) -> str:
        """최악의 한 줄 붙임을 줄 단위로 강제 분리 (재시도 실패 시 안전망)."""
        out_lines: list[str] = []
        for line in (text or "").splitlines():
            s = line.rstrip()
            m = re.search(
                r"^(?P<dialog>.*?(?:다음\s*목적지\s*\.\.\.|미안,?\s*잘\s*기억이,?))"
                r"\s*(?P<rest>(?:2016|사진을\s*꺼내|꺼내어|혜성에게\s*건네|건넨다).+)$",
                s,
            )
            if m:
                dialog = m.group("dialog").strip().rstrip(",")
                if not dialog.endswith((",", "…", "...", "?")):
                    dialog += ","
                rest = m.group("rest").strip()
                out_lines.append(dialog)
                if not rest.startswith("세진"):
                    rest = "세진은 " + rest
                out_lines.append(rest)
                continue
            out_lines.append(s)
        return "\n".join(out_lines).strip()

    def ask(self, user_text: str) -> str:
        user_text = (user_text or "").strip()
        if not user_text:
            return ""

        if self.world and self.persist_world:
            self.world.reflect_user_action(user_text)

        system = self._system_message(user_text)
        tagged_user = self._tag_user(user_text)

        assistant = self._generate(system, tagged_user)
        if self._needs_retry(user_text, assistant):
            assistant = self._generate(
                system,
                tagged_user,
                correction=(
                    "이전 답은 실패다. 화자 배정을 고쳐라.\n"
                    "1) 소설 나레이션 6~12문장.\n"
                    "2) `세진:` 없는 대사는 전부 이혜성 — 단독 줄.\n"
                    "3) 세진 행동(사진 꺼냄/건넴 등)은 다음 줄, 주어=세진.\n"
                    "4) BAD: '미안, 잘 기억이, 사진을 꺼내어…' 한 줄 금지.\n"
                    "5) 종양/병/약을 세진이 알거나 말하면 안 된다.\n"
                    "6) 헤더/INFO/[장면]/입력 `세진:` 대사 반복 금지. 본문만.\n"
                    "7) 낮/외출이면 세진은 깨어 동행. 잠든 채 끝내지 말 것."
                ),
            )
            if self._speaker_mashup(assistant):
                assistant = self._split_speaker_mashup(assistant)

        narrative = extract_narrative(assistant)
        if self._speaker_mashup(narrative):
            narrative = self._split_speaker_mashup(narrative)

        formatted = format_story_reply(
            narrative,
            state=self._format_state(user_text),
            user_name=self.user_display_name,
            character_name="한세진",
        )

        self.history.append({"role": "user", "content": tagged_user})
        self.history.append({"role": "assistant", "content": narrative or assistant})

        if self.memory and self.save_memory:
            self.memory.add_message("user", user_text)
            self.memory.add_message("assistant", formatted)
            keys = ("좋아", "싫어", "나는", "제 이름", "내 이름")
            if len(user_text) <= 120 and any(k in user_text for k in keys):
                self.memory.add_memory(user_text, kind="fact", importance=0.7)

        if self.relationship and any(k in user_text for k in ("고마워", "감사", "좋아")):
            self.relationship.apply(2, 1, reason="positive_user_signal", mood="warm")

        return formatted
