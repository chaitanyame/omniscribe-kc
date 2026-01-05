"""
Insights service using OpenRouter API.

This module provides functionality to generate AI insights from transcriptions
using the OpenRouter API with Claude 3.5 Sonnet.
"""

import logging
import json
import time
from typing import Optional, Dict, Any
import httpx

from app.config import settings

logger = logging.getLogger(__name__)


class InsightsService:
    """Service for generating AI insights using OpenRouter API."""

    def __init__(self):
        self.openrouter_api_key = settings.openrouter_api_key
        self.base_url = "https://openrouter.ai/api/v1"
        self.timeout = 300  # 5 minutes for insights generation
        self.max_retries = 3
        self.base_retry_delay = 2.0  # seconds

    async def generate_insights(
        self,
        transcript_text: str,
        template_code: str,
        system_prompt: Optional[str] = None,
        insight_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Generate AI insights from transcript text.

        Args:
            transcript_text: The transcription text to analyze
            template_code: Template code for context
            system_prompt: Optional custom system prompt
            insight_config: Optional insight configuration from template

        Returns:
            Dictionary containing:
                - summary: Brief summary of the content
                - key_points: List of key points
                - action_items: List of action items
                - tags: List of relevant tags
                - content: Full structured content

        Raises:
            httpx.HTTPError: If the API request fails
            ValueError: If the response is invalid
        """
        # Build system prompt
        if not system_prompt:
            system_prompt = self._build_default_system_prompt(template_code)

        # Build user prompt with transcript
        user_prompt = self._build_user_prompt(transcript_text, insight_config)

        # Make API call with retry logic
        last_error = None
        for attempt in range(self.max_retries):
            try:
                result = await self._call_openrouter(system_prompt, user_prompt)
                return self._parse_insights_response(result)

            except httpx.HTTPStatusError as e:
                last_error = e
                if e.response.status_code == 429:  # Rate limit
                    delay = self.base_retry_delay * (2 ** attempt)
                    logger.warning(f"Rate limited, retrying in {delay}s (attempt {attempt + 1}/{self.max_retries})")
                    time.sleep(delay)
                elif 500 <= e.response.status_code < 600:  # Server error
                    delay = self.base_retry_delay * (2 ** attempt)
                    logger.warning(f"Server error, retrying in {delay}s (attempt {attempt + 1}/{self.max_retries})")
                    time.sleep(delay)
                else:
                    raise  # Don't retry client errors

            except httpx.RequestError as e:
                last_error = e
                delay = self.base_retry_delay * (2 ** attempt)
                logger.warning(f"Request error, retrying in {delay}s (attempt {attempt + 1}/{self.max_retries})")
                time.sleep(delay)

        # All retries failed
        logger.error(f"Insights generation failed after {self.max_retries} attempts")
        raise last_error if last_error else Exception("Insights generation failed")

    async def _call_openrouter(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> Dict[str, Any]:
        """
        Call OpenRouter API to generate insights.

        Args:
            system_prompt: System prompt for the AI
            user_prompt: User prompt with transcript

        Returns:
            API response as dictionary
        """
        url = f"{self.base_url}/chat/completions"

        headers = {
            "Authorization": f"Bearer {self.openrouter_api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://omniscribe.localhost",  # Required by OpenRouter
            "X-Title": "OmniScribe",
        }

        payload = {
            "model": "anthropic/claude-3.5-sonnet",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
            "max_tokens": 4096,
            "response_format": {"type": "json_object"},
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            result = response.json()

            # Extract content from response
            content = result["choices"][0]["message"]["content"]
            return json.loads(content)

    def _build_default_system_prompt(self, template_code: str) -> str:
        """Build default system prompt based on template."""
        base_prompt = """You are an expert at analyzing meeting recordings and generating structured insights.

Your task is to analyze the provided transcript and generate a JSON response with the following structure:
{
  "summary": "A concise 2-3 sentence summary of the main discussion",
  "key_points": [
    "Key point 1",
    "Key point 2",
    "..."
  ],
  "action_items": [
    "Action item 1 (with owner if mentioned)",
    "Action item 2 (with owner if mentioned)",
    "..."
  ],
  "tags": [
    "relevant tag 1",
    "relevant tag 2",
    "..."
  ],
  "content": {
    "overview": "Detailed overview of the discussion",
    "topics_discussed": ["Topic 1", "Topic 2", "..."],
    "decisions_made": ["Decision 1", "Decision 2", "..."],
    "questions_raised": ["Question 1", "Question 2", "..."],
    "next_steps": ["Next step 1", "Next step 2", "..."]
  }
}

Guidelines:
- Be concise and specific
- Extract actionable insights
- Use professional language
- Only include information that is clearly stated in the transcript
- If information is not available, use empty arrays or null values
"""

        if template_code == "interview":
            base_prompt += """
For interview recordings, also include:
- Key skills or qualifications mentioned
- Candidate strengths and areas for improvement
- Overall assessment
"""
        elif template_code == "classroom":
            base_prompt += """
For classroom recordings, also include:
- Key learning objectives covered
- Important concepts explained
- Student questions and answers
- Homework or assignments mentioned
"""
        elif template_code == "brainstorm":
            base_prompt += """
For brainstorming sessions, also include:
- Main ideas generated
- Creative solutions proposed
- Follow-up actions
- Participants and their contributions
"""

        return base_prompt

    def _build_user_prompt(
        self,
        transcript_text: str,
        insight_config: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Build user prompt with transcript."""
        prompt = f"Please analyze the following transcript and generate structured insights:\n\n{transcript_text}\n\n"

        if insight_config:
            prompt += "\nAdditional context:\n"
            if "focus_areas" in insight_config:
                prompt += f"- Focus areas: {', '.join(insight_config['focus_areas'])}\n"
            if "output_format" in insight_config:
                prompt += f"- Output format: {insight_config['output_format']}\n"

        return prompt

    def _parse_insights_response(self, response: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse and validate insights response from OpenRouter.

        Args:
            response: Raw API response

        Returns:
            Validated insights dictionary

        Raises:
            ValueError: If response is invalid
        """
        # Validate required fields
        required_fields = ["summary", "key_points", "action_items", "tags", "content"]
        for field in required_fields:
            if field not in response:
                raise ValueError(f"Missing required field in insights response: {field}")

        # Ensure arrays are lists
        for array_field in ["key_points", "action_items", "tags"]:
            if not isinstance(response[array_field], list):
                response[array_field] = []

        # Ensure content is a dict
        if not isinstance(response["content"], dict):
            response["content"] = {}

        return response


# Singleton instance
insights_service = InsightsService()
