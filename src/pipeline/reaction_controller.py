"""Generic reaction helpers driven by ReactionConfig (story JSON)."""
from __future__ import annotations

import copy
import re
from typing import Any

from src.pipeline.reaction_config import ReactionConfig


class ReactionController:
    def __init__(self, config: ReactionConfig) -> None:
        self.cfg = config

    def _char_state(self, state: dict[str, Any]) -> dict[str, Any]:
        cs = state.get("character_states") or {}
        return dict(cs.get(self.cfg.facing_character_id) or {})

    def _user_state(self, state: dict[str, Any]) -> dict[str, Any]:
        cs = state.get("character_states") or {}
        return dict(cs.get(self.cfg.user_state_key) or {})

    def is_asleep(self, state: dict[str, Any]) -> bool:
        asleep_cfg = self.cfg.asleep
        flags = state.get("flags") or {}
        flag = str(asleep_cfg.get("flag") or "")
        if flag and flags.get(flag) is True:
            return True
        char = self._char_state(state)
        if asleep_cfg.get("check_aware_false", True) and char.get("aware") is False:
            return True
        mood = str(asleep_cfg.get("mood") or "asleep")
        return char.get("mood") == mood

    def matching_transition(self, text: str) -> dict[str, Any] | None:
        raw = text or ""
        if not raw.strip():
            return None
        for transition in self.cfg.scene_transitions:
            if self._transition_matches(raw, transition):
                return transition
        return None

    def _transition_matches(self, raw: str, transition: dict[str, Any]) -> bool:
        detect = transition.get("detect") or {}
        time_jump = list(detect.get("time_jump") or [])
        day_out = list(detect.get("day_out") or [])
        hope_patterns = list(detect.get("hope_exclude_patterns") or [])
        char_day_speech = str(detect.get("character_day_speech_pattern") or "")
        thresholds = detect.get("thresholds") or {}
        score_need = int(thresholds.get("score") or 4)
        day_need = int(thresholds.get("day_hits") or 2)

        hope_only = False
        for pat in hope_patterns:
            if re.search(pat, raw):
                hope_only = True
                break

        score = 0
        if any(m in raw for m in time_jump):
            score += 3
        if "아침" in raw and not hope_only:
            score += 1
        day_hits = sum(1 for m in day_out if m in raw)
        score += min(day_hits, 4)
        if char_day_speech and re.search(char_day_speech, raw):
            score += 2

        if day_hits >= 2 and any(m in raw for m in time_jump):
            return True
        if day_hits >= 3 and score >= score_need:
            return True
        if hope_only and day_hits < 2 and not any(m in raw for m in time_jump):
            return False
        return score >= score_need and day_hits >= day_need

    def effective_asleep(self, state: dict[str, Any], user_text: str) -> bool:
        if self.matching_transition(user_text):
            return False
        return self.is_asleep(state)

    def format_state(self, state: dict[str, Any], user_text: str) -> dict[str, Any]:
        st = copy.deepcopy(state or {})
        transition = self.matching_transition(user_text)
        if not transition:
            return st
        patch = transition.get("state_patch") or {}
        for key in ("location", "time"):
            if key in patch:
                st[key] = patch[key]
        if "flags" in patch:
            flags = dict(st.get("flags") or {})
            flags.update(patch["flags"] or {})
            st["flags"] = flags
        if "character_states" in patch:
            st["character_states"] = copy.deepcopy(patch["character_states"])
        if "npcs" in patch:
            st["npcs"] = copy.deepcopy(patch["npcs"])
        return st

    def style_hard_block(self) -> str:
        lines = [self.cfg.fill(str(x)) for x in (self.cfg.narration.get("style_hard") or [])]
        secrets = list(self.cfg.secrets.get("markers") or [])
        if secrets:
            lines.append(
                self.cfg.fill(
                    "비밀 마커("
                    + "/".join(secrets[:8])
                    + " 등) = {short} 비인지. {short}이 떠올리거나 말하면 실패."
                )
            )
        if self.cfg.dialogue_prefixes:
            lines.append(
                self.cfg.fill(
                    "{short} 대사 = 입력의 {prefixes} 줄만. 그 외 대사는 {user}."
                )
            )
        return "[style_hard]\n" + "\n".join(f"- {ln}" for ln in lines if ln)

    def transition_prompt_block(self, user_text: str) -> str:
        transition = self.matching_transition(user_text)
        if not transition:
            return ""
        prompts = transition.get("prompt_blocks") or {}
        active = str(prompts.get("active") or "").strip()
        return self.cfg.fill(active)

    def asleep_prompt_block(self, state: dict[str, Any], user_text: str) -> str:
        if not self.effective_asleep(state, user_text):
            return ""
        # Prefer transition-specific asleep text only when no transition; else global
        text = str((self.cfg.asleep.get("prompt_block") or "")).strip()
        if not text:
            text = (
                "지금 {character}은(는) 깊이 잠들어 있다(aware=false).\n"
                "사용자 입력의 통증·행동·독백·비밀 언급은 {user}의 것이다.\n"
                "{short}은(는) 인지·대사·반응 없음. 소설 본문 6~12문장. 헤더/INFO 금지."
            )
        return "[hard_constraint]\n" + self.cfg.fill(text)

    def input_contract_block(self) -> str:
        lines = [self.cfg.fill(str(x)) for x in (self.cfg.narration.get("input_contract") or [])]
        secrets = list(self.cfg.secrets.get("markers") or [])
        if secrets:
            lines.append(
                self.cfg.fill(
                    "비밀("
                    + ", ".join(secrets[:10])
                    + " 등) = {short} **절대 모름**. 속마음/대사/서술에 넣지 말 것."
                )
            )
        return "[input_contract]\n" + "\n".join(f"- {ln}" for ln in lines if ln)

    def tag_user_tips(self, state: dict[str, Any], user_text: str) -> list[str]:
        uname = self.cfg.user_display_name
        tips = [
            f"아래는 사용자({uname})의 입력이다.",
            f"{self.cfg.character_display_name}의 행동·대사가 아니다.",
        ]
        if self.cfg.dialogue_prefixes:
            tips.append(
                "캐릭터 대사로 확정된 줄만 "
                + " / ".join(f"`{p}`" for p in self.cfg.dialogue_prefixes)
                + " 이다."
            )
        tips.append("그 외 따옴표·독백은 사용자.")
        if self.cfg.secrets.get("markers"):
            tips.append(
                self.cfg.fill("비밀 마커는 {short}이(가) 모른다.")
            )
        tips.append("대사 줄과 행동 줄을 붙이지 말 것.")

        transition = self.matching_transition(user_text)
        if transition:
            tip = str((transition.get("user_tips") or {}).get("active") or "")
            if tip:
                tips.append(self.cfg.fill(tip))
        elif self.effective_asleep(state, user_text):
            tip = str((self.cfg.asleep.get("user_tip") or "")).strip()
            if not tip:
                tip = "현재 {short}은(는) 잠듦. *행동*·독백은 사용자만의 것."
            tips.append(self.cfg.fill(tip))
        return tips

    def speaker_mashup(self, text: str) -> bool:
        raw = text or ""
        if not raw.strip():
            return False
        guard = self.cfg.speaker_guard
        act_pats = [str(p) for p in (guard.get("character_act_patterns") or []) if p]
        user_pats = [str(p) for p in (guard.get("user_dialogue_patterns") or []) if p]
        if not act_pats and not user_pats:
            return False

        prefixes = self.cfg.dialogue_prefixes
        for line in raw.splitlines():
            s = line.strip()
            if not s:
                continue
            if any(s.startswith(p) for p in prefixes):
                continue
            has_user = any(re.search(p, s) for p in user_pats)
            has_act = any(re.search(p, s) for p in act_pats)
            if has_user and has_act:
                return True
            line_pat = str(guard.get("mashup_line_pattern") or "")
            if line_pat and re.search(line_pat, s):
                return True

        flat = re.sub(r"\s+", " ", raw)
        flat_pat = str(guard.get("mashup_flat_pattern") or "")
        if flat_pat and re.search(flat_pat, flat):
            return True
        return False

    def split_speaker_mashup(self, text: str) -> str:
        guard = self.cfg.speaker_guard
        split_pat = str(guard.get("split_pattern") or "")
        if not split_pat:
            return (text or "").strip()
        subject = str(
            guard.get("split_subject_prefix")
            or f"{self.cfg.character_short_name}은 "
        )
        out_lines: list[str] = []
        for line in (text or "").splitlines():
            s = line.rstrip()
            m = re.search(split_pat, s)
            if m and "dialog" in m.groupdict() and "rest" in m.groupdict():
                dialog = m.group("dialog").strip().rstrip(",")
                if not dialog.endswith((",", "…", "...", "?")):
                    dialog += ","
                rest = m.group("rest").strip()
                out_lines.append(dialog)
                if not rest.startswith(self.cfg.character_short_name):
                    rest = subject + rest
                out_lines.append(rest)
                continue
            out_lines.append(s)
        return "\n".join(out_lines).strip()

    def needs_retry(self, state: dict[str, Any], user_text: str, assistant: str, *, narrative: str) -> bool:
        if self.speaker_mashup(assistant):
            return True

        markers = list(self.cfg.secrets.get("markers") or [])
        leak_words = list(self.cfg.secrets.get("leak_pronouns") or [])
        short = self.cfg.character_short_name
        if markers and any(s in assistant for s in markers):
            if short and short in assistant:
                return True
            if any(p in assistant for p in leak_words):
                return True

        min_sentences = int(self.cfg.narration.get("min_sentences") or 4)
        min_chars = int(self.cfg.narration.get("min_chars") or 180)
        sentences = [
            s for s in re.split(r"(?<=[.!?…。])\s+|\n+", narrative or "") if s.strip()
        ]
        if len(sentences) < min_sentences and len(narrative or "") < min_chars:
            return True

        if self.effective_asleep(state, user_text):
            hijack = list(self.cfg.retry.get("asleep_hijack_markers") or [])
            if hijack and short and short in assistant and any(m in assistant for m in hijack):
                return True
        return False

    def correction_text(self) -> str:
        return self.cfg.fill(str(self.cfg.retry.get("correction") or ""))
