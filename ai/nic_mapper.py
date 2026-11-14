"""NIC code classification and mapping.

Suggests NIC codes for business activities using Gemini AI, with
confirmation flags for uncertain mappings. Never invents NIC codes.
"""

from __future__ import annotations

from typing import Any

from ai.gemini_client import GeminiClient
from ai.prompts import NIC_MAPPING_PROMPT_TEMPLATE
from config import get_config
from utils.logger import get_logger
from utils.privacy import redact_for_ai

logger = get_logger("nic_mapper")


class NICRecommendation:
    """A single NIC code recommendation."""

    def __init__(
        self,
        code: str | None,
        description: str | None,
        confidence: float,
        reasoning: str,
        is_primary: bool = False,
        needs_confirmation: bool = True,
        source: str = "ai_suggestion",
    ):
        self.code = code
        self.description = description
        self.confidence = confidence
        self.reasoning = reasoning
        self.is_primary = is_primary
        self.needs_confirmation = needs_confirmation
        self.source = source

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "description": self.description,
            "confidence": self.confidence,
            "reasoning": self.reasoning,
            "is_primary": self.is_primary,
            "needs_confirmation": self.needs_confirmation,
            "source": self.source,
        }


class NICMappingResult:
    """Container for NIC mapping results."""

    def __init__(self) -> None:
        self.primary: NICRecommendation | None = None
        self.additional: list[NICRecommendation] = []
        self.uncertain: list[str] = []
        self.source: str = "none"
        self.success: bool = False
        self.error: str | None = None


class NICMapper:
    """Maps business activities to NIC codes."""

    def __init__(self, client: GeminiClient | None = None):
        self.client = client or GeminiClient()
        self.cfg = get_config()

    def map_activity(self, activity: str) -> NICMappingResult:
        """Map a business activity description to NIC codes."""
        result = NICMappingResult()

        if not activity or not activity.strip():
            result.error = "No business activity provided"
            result.success = False
            return result

        if not self.client.is_available():
            result.error = "Gemini client not available"
            result.success = False
            return result

        prompt = NIC_MAPPING_PROMPT_TEMPLATE.format(activity=activity)
        try:
            parsed = self.client.generate_json(prompt, redact_for_ai({}))
            if parsed is None:
                result.error = "Gemini returned invalid NIC mapping JSON"
                result.success = False
                return result

            result.source = parsed.get("source", "ai_suggestion")

            primary = parsed.get("primary_activity")
            if primary:
                result.primary = NICRecommendation(
                    code=primary.get("code"),
                    description=primary.get("description"),
                    confidence=float(primary.get("confidence", 0.5)),
                    reasoning=primary.get("reasoning", ""),
                    is_primary=True,
                    needs_confirmation=bool(primary.get("needs_confirmation", True)),
                    source=result.source,
                )

            for item in parsed.get("additional_activities", []) or []:
                result.additional.append(
                    NICRecommendation(
                        code=item.get("code"),
                        description=item.get("description"),
                        confidence=float(item.get("confidence", 0.5)),
                        reasoning=item.get("reasoning", ""),
                        is_primary=False,
                        needs_confirmation=bool(item.get("needs_confirmation", True)),
                        source=result.source,
                    )
                )

            result.uncertain = parsed.get("uncertain_classifications", []) or []
            result.success = True
            logger.info(
                "NIC mapping complete: primary=%s, additional=%d, uncertain=%d",
                result.primary.code if result.primary else None,
                len(result.additional),
                len(result.uncertain),
            )
        except Exception as exc:  # noqa: BLE001
            logger.error(
                "NIC mapping failed (%s)",
                type(exc).__name__,
            )
            result.error = "NIC mapping failed. Check application logs."
            result.success = False

        return result

    def needs_confirmation(self, result: NICMappingResult) -> bool:
        """Return True if any recommendation requires user confirmation."""
        if result.primary and result.primary.needs_confirmation:
            return True
        if any(r.needs_confirmation for r in result.additional):
            return True
        return False
