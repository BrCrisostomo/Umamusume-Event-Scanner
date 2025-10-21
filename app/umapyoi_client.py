from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import requests

# NOTE: This client focuses on the character and support card endpoints.
# Base: https://umapyoi.net - refer to their API docs for the latest endpoints


class UmapyoiError(Exception):
    pass


@dataclass
class Character:
    id: str
    name: str
    rarity: Optional[str] = None
    additional: Dict[str, Any] = None  # extra fields preserved


@dataclass
class SupportCard:
    id: str
    name: str
    type: Optional[str] = None
    additional: Dict[str, Any] = None


class UmapyoiClient:
    def __init__(self, base_url: str = "https://umapyoi.net/api") -> None:
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "User-Agent": "umapyoi-event-scanner/1.0 (+https://example.local)",
        })

    def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
        url = f"{self.base_url}/{path.lstrip('/')}"
        try:
            resp = self.session.get(url, params=params, timeout=20)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as exc:  # pragma: no cover - network
            raise UmapyoiError(str(exc)) from exc

    # Characters
    def list_characters(self) -> List[Character]:
        data = self._get("characters")
        results: List[Character] = []
        for item in data:
            results.append(Character(
                id=str(item.get("id")),
                name=str(item.get("name")),
                rarity=item.get("rarity"),
                additional={k: v for k, v in item.items() if k not in {"id", "name", "rarity"}},
            ))
        return results

    def get_character(self, character_id: str) -> Character:
        data = self._get(f"characters/{character_id}")
        return Character(
            id=str(data.get("id")),
            name=str(data.get("name")),
            rarity=data.get("rarity"),
            additional={k: v for k, v in data.items() if k not in {"id", "name", "rarity"}},
        )

    # Support cards
    def list_support_cards(self) -> List[SupportCard]:
        data = self._get("support_cards")
        results: List[SupportCard] = []
        for item in data:
            results.append(SupportCard(
                id=str(item.get("id")),
                name=str(item.get("name")),
                type=item.get("type"),
                additional={k: v for k, v in item.items() if k not in {"id", "name", "type"}},
            ))
        return results

    def get_support_card(self, card_id: str) -> SupportCard:
        data = self._get(f"support_cards/{card_id}")
        return SupportCard(
            id=str(data.get("id")),
            name=str(data.get("name")),
            type=data.get("type"),
            additional={k: v for k, v in data.items() if k not in {"id", "name", "type"}},
        )
