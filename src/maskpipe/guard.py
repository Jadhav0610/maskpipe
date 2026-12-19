"""LLM prompt guard: redact personal data before a prompt leaves your network,
then put the original values back into the model's answer.

    guard = PromptGuard()                       # one guard per conversation
    safe_call = guard.wrap(my_llm_function)     # my_llm_function(prompt: str) -> str
    answer = safe_call(prompt_containing_a_name_and_a_pan)

The model only ever sees <PERSON_1>, <PAN_1> and so on. A prompt that hits a 'block' rule
(by default: Aadhaar numbers) is not sent at all and PromptBlocked is raised.
"""
from collections.abc import Callable
from dataclasses import dataclass, field

from maskpipe.audit.trail import AuditTrail
from maskpipe.hashing import get_salt
from maskpipe.policy.engine import get_profile
from maskpipe.redact import TokenVault, redact_text, restore


class PromptBlocked(Exception):
    """Raised instead of calling the model when the policy says the text must not leave."""

    def __init__(self, entity_types):
        self.entity_types = sorted(set(entity_types))
        super().__init__(f"prompt blocked by policy (found: {', '.join(self.entity_types)})")


@dataclass
class GuardedPrompt:
    text: str
    blocked: bool = False
    found: list = field(default_factory=list)


class PromptGuard:
    def __init__(self, profile="llm_prompt", policy=None, audit_path=None, salt=None):
        self.profile = get_profile(profile, policy) if isinstance(profile, str) else profile
        self.salt = salt or get_salt()
        self.audit_path = audit_path
        self.vault = TokenVault()   # keeps <PERSON_1> numbering stable across a conversation

    def _redact(self, text, source):
        if self.audit_path:
            with AuditTrail(self.audit_path) as trail:
                return redact_text(text, self.profile, self.salt, vault=self.vault,
                                   audit=trail, source=source)
        return redact_text(text, self.profile, self.salt, vault=self.vault, source=source)

    def protect(self, prompt: str) -> GuardedPrompt:
        res = self._redact(prompt, "llm-prompt")
        return GuardedPrompt(res.text, res.blocked, [d.type for d in res.detections])

    def protect_messages(self, messages: list[dict]):
        """Chat format: [{'role': ..., 'content': ...}]. Returns (safe_messages, found_types)."""
        safe, found, blocked = [], [], False
        for m in messages:
            res = self._redact(m["content"], f"llm-{m.get('role', 'message')}")
            safe.append({**m, "content": res.text})
            found += [d.type for d in res.detections]
            blocked = blocked or res.blocked
        if blocked:
            raise PromptBlocked(found)
        return safe, found

    def restore(self, response: str) -> str:
        return restore(response, self.vault.mapping)

    def wrap(self, call_llm: Callable[[str], str]) -> Callable[[str], str]:
        def guarded(prompt: str) -> str:
            gp = self.protect(prompt)
            if gp.blocked:
                raise PromptBlocked(gp.found)
            return self.restore(call_llm(gp.text))
        return guarded

    def wrap_messages(self, call_llm: Callable[[list[dict]], str]) -> Callable[[list[dict]], str]:
        def guarded(messages: list[dict]) -> str:
            safe, _ = self.protect_messages(messages)
            return self.restore(call_llm(safe))
        return guarded