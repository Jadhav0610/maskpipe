"""YAML policy: which action to apply to which entity type, per profile."""
from dataclasses import dataclass
from pathlib import Path

import yaml

ACTIONS = ("mask", "hash", "tokenize", "block")
ENTITY_TYPES = ("AADHAAR", "PAN", "GSTIN", "IFSC", "PHONE", "UPI", "EMAIL", "PERSON", "ADDRESS")
DEFAULT_POLICY = Path(__file__).parent / "default.yaml"


@dataclass(frozen=True)
class Profile:
    name: str
    min_confidence: float
    use_ner: bool
    use_spacy: bool
    default_action: str
    actions: dict

    def action_for(self, etype: str) -> str:
        return self.actions.get(etype, self.default_action)


def _check_action(where: str, action: str) -> str:
    if action not in ACTIONS:
        raise ValueError(f"{where}: unknown action {action!r} (choose from {', '.join(ACTIONS)})")
    return action


def load_policy(path=None) -> dict:
    """Load a policy file and return {profile_name: Profile}."""
    src = Path(path) if path else DEFAULT_POLICY
    data = yaml.safe_load(src.read_text(encoding="utf-8")) or {}
    raw_profiles = data.get("profiles")
    if not raw_profiles:
        raise ValueError(f"{src}: no 'profiles' section")
    profiles = {}
    for name, cfg in raw_profiles.items():
        cfg = cfg or {}
        default = _check_action(f"{name}.default_action", cfg.get("default_action", "mask"))
        actions = {}
        for etype, action in (cfg.get("actions") or {}).items():
            if etype not in ENTITY_TYPES:
                raise ValueError(f"{name}.actions: unknown entity type {etype!r}")
            actions[etype] = _check_action(f"{name}.actions.{etype}", action)
        use_spacy = bool(cfg.get("use_spacy", False))
        profiles[name] = Profile(
            name=name,
            min_confidence=float(cfg.get("min_confidence", 0.5)),
            use_ner=bool(cfg.get("use_ner", True)) or use_spacy,
            use_spacy=use_spacy,
            default_action=default,
            actions=actions,
        )
    return profiles


def get_profile(name: str, path=None) -> Profile:
    profiles = load_policy(path)
    if name not in profiles:
        raise KeyError(f"unknown profile {name!r}; available: {', '.join(sorted(profiles))}")
    return profiles[name]