import re
from typing import Optional
from app.config.settings import settings
from app.schemas.contracts import ExtractedDetailsSchema

URGENT_KEYWORDS = [
    "burning smell", "smell burning", "spark", "sparks", "smoke", "fire",
    "shock", "electric shock", "gas leak", "jalne ki badboo", "जलने की बदबू", "धुआं", "चिंगारी"
]
DNC_KEYWORDS = [
    "do not call", "don't call", "stop calling", "mat call karo", "फोन मत करो", "कॉल मत करो"
]
CONTRADICTION_KEYWORDS = [
    "not be home", "won't be home", "out of town", "ghar par nahi", "नहीं रहूंगा", "नहीं रहूंगी", "cancel"
]
AMBIGUOUS_TIME_KEYWORDS = [
    "after lunch", "maybe", "sometime", "whenever", "kabhi bhi", "दोपहर के बाद शायद"
]


class GeminiLLMService:
    def __init__(self):
        self.model_name = settings.gemini_model
        self.enabled = bool(settings.google_api_key)
        self._llm = None
        if self.enabled:
            try:
                from langchain_google_genai import ChatGoogleGenerativeAI
                self._llm = ChatGoogleGenerativeAI(
                    model=self.model_name,
                    google_api_key=settings.google_api_key,
                    temperature=0.1,
                )
            except Exception:
                self._llm = None

    def extract_details(
        self,
        message: str,
        keypad_response: Optional[str] = None,
        fallback_landmark: Optional[str] = None,
        fallback_problem: Optional[str] = None,
    ) -> ExtractedDetailsSchema:
        text = (message or "").strip()
        lower = text.lower()

        is_hindi = any("\u0900" <= ch <= "\u097f" for ch in text) or any(
            w in lower for w in ["mera", "meri", "nahi", "kal", "baje", "ghar"]
        )
        language = "Hindi" if is_hindi else "English"

        urgent = any(k in lower or k in text for k in URGENT_KEYWORDS)
        dnc = any(k in lower or k in text for k in DNC_KEYWORDS)
        contradiction = keypad_response == "1" and any(k in lower or k in text for k in CONTRADICTION_KEYWORDS)
        ambiguous_time = any(k in lower or k in text for k in AMBIGUOUS_TIME_KEYWORDS)

        slot_match = re.search(r"\b(0?9|1[0-8]):00-(1[0-9]|19):00\b", text)
        slot = slot_match.group(0) if slot_match else None
        if not slot:
            if "2 pm" in lower or "4 pm" in lower or "14:00" in lower or "2 se 4" in lower:
                slot = "14:00-16:00"
            elif "11" in lower and "1" in lower:
                slot = "11:00-13:00"
            elif "9" in lower or "morning" in lower:
                slot = "09:00-11:00"
            elif "4" in lower or "6" in lower or "evening" in lower:
                slot = "16:00-18:00"

        landmark = fallback_landmark
        lm_match = re.search(r"(?:near|landmark|station|mall|junction|के पास)\s+([A-Za-z0-9\s.,-]+)", text, re.I)
        if lm_match:
            landmark = lm_match.group(1).strip()[:120]

        problem = fallback_problem
        if "washing machine" in lower or "वाशिंग मशीन" in text:
            problem = "Washing machine repair" if not urgent else "Washing machine fault"
        elif "fridge" in lower or "refrigerator" in lower or "फ्रिज" in text:
            problem = "Refrigerator cooling/repair"
        elif "ac" in lower or "air conditioner" in lower:
            problem = "Air conditioner service/repair"
        elif "microwave" in lower or "माइक्रोवेव" in text:
            problem = "Microwave oven fault"

        if urgent:
            problem = f"URGENT HAZARD: {text}" if text else "URGENT HAZARD reported"

        requires_human = urgent or dnc or contradiction or ambiguous_time
        complete = bool(problem and landmark and slot and not requires_human)

        ambiguity_reason = None
        if urgent:
            ambiguity_reason = "Hazardous condition (burning smell / electrical safety risk) detected."
        elif dnc:
            ambiguity_reason = "Customer requested Do Not Call."
        elif contradiction:
            ambiguity_reason = "Customer pressed 1 to confirm but stated they will not be home."
        elif ambiguous_time:
            ambiguity_reason = "Ambiguous time preference requires human clarification."
        elif not slot:
            ambiguity_reason = "Missing explicit preferred time slot."

        return ExtractedDetailsSchema(
            appliance_problem=problem,
            address_landmark=landmark,
            preferred_time_slot=slot,
            language=language,
            information_complete=complete,
            requires_human=requires_human,
            urgent=urgent,
            contradiction_detected=contradiction,
            do_not_call=dnc,
            ambiguity_reason=ambiguity_reason,
        )


llm_service = GeminiLLMService()
