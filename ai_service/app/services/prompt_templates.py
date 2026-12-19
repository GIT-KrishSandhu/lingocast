"""
LingoCast Reusable Prompt Engineering Engine
Tailors prompt construction, tone, content types, and regeneration instructions
specifically for public awareness, emergency alerts, educational drives, and organizational notices.
"""

from typing import Optional, Any
from app.schemas.generation import ContentGenerationRequest


CAMPAIGN_TYPE_GUIDELINES = {
    "AWARENESS": (
        "Focus on community public interest, preventive healthcare, civic responsibility, or environmental welfare. "
        "Use encouraging, positive, and civic-minded framing. Clearly explain WHY this matters to citizens and WHAT "
        "simple steps they can take."
    ),
    "EMERGENCY": (
        "Focus on immediate citizen safety, crisis management, evacuation, or urgent health hazards. "
        "Prioritize the most critical safety directives in the very first sentence. "
        "Use high-clarity, high-urgency language with ZERO ambiguity. State emergency helpline numbers or official sources."
    ),
    "EDUCATIONAL": (
        "Focus on educational opportunities, youth skill initiatives, scholarships, or digital literacy. "
        "Use motivating, empowering language. State eligibility, required documents, key dates, and official application portals clearly."
    ),
    "ORGANIZATIONAL": (
        "Focus on institutional notices, policy updates, public administration decisions, or regulatory announcements. "
        "Maintain authoritative, neutral, transparent, and courteous tone. Provide reference numbers, effective dates, and contact offices."
    ),
}

CONTENT_TYPE_GUIDELINES = {
    "ANNOUNCEMENT": "Produce a well-structured official announcement with a strong headline, context, and clear details.",
    "ALERT": "Produce a high-impact alert emphasizing critical time-sensitive information and immediate action required.",
    "UPDATE": "Produce a progress or status update highlighting recent developments and what to expect next.",
    "INVITATION": "Produce an inviting community circular detailing event/booth dates, times, locations, and attendance instructions.",
    "REMINDER": "Produce a concise reminder emphasizing an upcoming deadline or scheduled public service drive.",
}

TONE_GUIDELINES = {
    "informative": "Neutral, factual, objective, and easy to understand for the general public.",
    "urgent": "Time-critical, authoritative, directive, emphasizing immediate attention.",
    "empathetic": "Compassionate, warm, supportive, emphasizing care for vulnerable populations.",
    "formal": "Professional, administrative, respectful, adhering to official institutional norms.",
    "accessible": "Simple, plain language, avoiding jargon or complex bureaucratic terminology.",
}

LENGTH_CONSTRAINTS = {
    "short": "Keep body extremely concise, strictly under 180 characters (suitable for SMS or quick push alerts).",
    "medium": "Provide a balanced message of 2-3 concise paragraphs, around 350-500 characters (suitable for WhatsApp or notices).",
    "long": "Provide a comprehensive, detailed message with full context, bullet points, and contact information (suitable for official emails and circulars).",
}


class PromptTemplateEngine:
    """Constructs optimized, structured prompts for the Gemini generation pipeline."""

    @classmethod
    def build_system_instruction(cls) -> str:
        return (
            "You are LingoCast's AI Public Communication Engine, developed for public awareness and mass communication. "
            "You create highly accessible, culturally respectful, ethical, and effective public announcements in Indian contexts. "
            "Never invent false emergency information or unverified health claims. "
            "Format responses strictly as valid JSON with 'subject' and 'body' fields."
        )

    @classmethod
    def build_prompt(cls, request: ContentGenerationRequest) -> str:
        campaign_type = request.campaign_type.upper() if request.campaign_type else "AWARENESS"
        content_type = request.requested_content_type.upper() if request.requested_content_type else "ANNOUNCEMENT"
        tone = request.tone.lower() if request.tone else "informative"
        length_format = getattr(request, "length_format", "medium") or "medium"
        is_regeneration = getattr(request, "is_regeneration", False)
        regeneration_instruction = getattr(request, "regeneration_instruction", None)

        category_guide = CAMPAIGN_TYPE_GUIDELINES.get(campaign_type, CAMPAIGN_TYPE_GUIDELINES["AWARENESS"])
        content_guide = CONTENT_TYPE_GUIDELINES.get(content_type, CONTENT_TYPE_GUIDELINES["ANNOUNCEMENT"])
        tone_guide = TONE_GUIDELINES.get(tone, TONE_GUIDELINES["informative"])
        length_guide = LENGTH_CONSTRAINTS.get(length_format, LENGTH_CONSTRAINTS["medium"])

        channel_guide = {
            "EMAIL": "Format with a clear, engaging subject line and structured paragraphs.",
            "SMS": "Format as a single punchy paragraph under 160 characters without subject line.",
            "WHATSAPP": "Format with clear spacing, key points highlighted, and clear action steps.",
            "PUSH": "Format with a brief notification title (under 50 chars) and body under 120 chars.",
            "WEB": "Format as an informative public bulletin with a prominent headline.",
        }.get(request.channel_type.upper() if request.channel_type else "EMAIL", "Provide clear subject and body.")

        regeneration_section = ""
        if is_regeneration:
            regeneration_section = f"""
REGENERATION DIRECTIVE:
This is a revision of a previously generated message. 
Specific revision instruction from Communication Specialist: "{regeneration_instruction or 'Provide a fresh variation with improved clarity and impact.'}"
Please adapt the output to directly address this feedback.
"""

        prompt = f"""
Please generate public communication campaign content according to the following specifications:

CAMPAIGN DETAILS:
- Title: {request.campaign_title}
- Category: {campaign_type}
- Format: {content_type}
- Target Channel: {request.channel_type or 'General'}
- Language: {request.requested_language}
- Tone: {tone} ({tone_guide})
- Length Guideline: {length_guide}
- Background Context: {request.campaign_description or 'Public communication initiative.'}
- Key Objectives: {request.campaign_objectives or 'Raise public awareness and prompt positive action.'}

DOMAIN SPECIFIC GUIDANCE:
{category_guide}

FORMAT & CHANNEL GUIDANCE:
{content_guide}
{channel_guide}

PERSONALIZATION PLACEHOLDERS:
Use LingoCast's supported template placeholders naturally inside the message body (for example: greeting with `{{{{recipient_name}}}}`, referencing `{{{{city}}}}` or `{{{{state}}}}`, attributing `{{{{organization_name}}}}`, and closing with `{{{{contact_info}}}}` or `{{{{date}}}}` where appropriate). Keep the exact double-curly-brace syntax (e.g., `{{{{recipient_name}}}}`, `{{{{city}}}}`, `{{{{organization_name}}}}`, `{{{{contact_info}}}}`) and do NOT invent any other `{{{{...}}}}` placeholder names.
{regeneration_section}

OUTPUT SPECIFICATION:
Return ONLY a valid JSON object with the following schema:
{{
  "subject": "Compelling headline or subject line (null if SMS format)",
  "body": "Complete message text properly structured for readability"
}}
Do not include markdown fences, comments, or preamble outside the JSON string.
"""
        return prompt.strip()

