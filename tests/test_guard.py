import pytest

from maskpipe.guard import PromptBlocked, PromptGuard
from maskpipe.validators.verhoeff import check_digit

AADHAAR = "23456789012" + check_digit("23456789012")


def test_model_never_sees_raw_values_and_answer_is_restored():
    seen = []

    def fake_llm(prompt):
        seen.append(prompt)
        return f"Sure. I will write to {prompt.split('to ')[1].split(',')[0]} about the filing."

    guard = PromptGuard()
    answer = guard.wrap(fake_llm)("Draft a mail to Mr Ramesh Gowda, PAN ABCPE1234F")
    assert "Ramesh Gowda" not in seen[0] and "ABCPE1234F" not in seen[0]
    assert "<PERSON_1>" in seen[0] and "<PAN_1>" in seen[0]
    assert "Ramesh Gowda" in answer


def test_blocked_prompt_never_reaches_the_model():
    called = []
    guard = PromptGuard()
    with pytest.raises(PromptBlocked) as exc:
        guard.wrap(lambda p: called.append(p) or "x")(f"my aadhaar is {AADHAAR}")
    assert "AADHAAR" in exc.value.entity_types and AADHAAR not in str(exc.value)
    assert called == []


def test_chat_messages_share_one_token_numbering():
    guard = PromptGuard()
    received = []

    def fake_llm(messages):
        received.extend(messages)
        return "Noted: <PERSON_1>"

    out = guard.wrap_messages(fake_llm)([
        {"role": "system", "content": "You help with letters."},
        {"role": "user", "content": "Write to Mr Ramesh Gowda"},
        {"role": "user", "content": "Also copy Mr Ramesh Gowda"},
    ])
    assert [m["role"] for m in received] == ["system", "user", "user"]
    assert all("Ramesh" not in m["content"] for m in received)
    assert received[1]["content"].count("<PERSON_1>") == 1 and "<PERSON_1>" in received[2]["content"]
    assert out == "Noted: Ramesh Gowda"


def test_messages_with_blocked_content_raise():
    guard = PromptGuard()
    with pytest.raises(PromptBlocked):
        guard.protect_messages([{"role": "user", "content": f"id {AADHAAR}"}])


def test_guard_audit_is_hash_only(tmp_path):
    db = tmp_path / "guard.db"
    guard = PromptGuard(audit_path=db)
    guard.protect("mail Mr Ramesh Gowda, PAN ABCPE1234F")
    blob = db.read_bytes()
    assert b"ABCPE1234F" not in blob and b"Ramesh" not in blob