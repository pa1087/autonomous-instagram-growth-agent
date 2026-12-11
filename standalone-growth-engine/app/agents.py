"""Composable growth agents with local Ollama, optional OpenAI, and zero-cost baseline providers."""
import json
import os
import re

import requests
from openai import OpenAI


class ModelAgent:
    def __init__(self):
        self.provider = os.getenv("AI_PROVIDER", "ollama").strip().lower()
        self.model = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
        self.ollama_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
        self.timeout = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "180"))
        self.openai_model = os.getenv("OPENAI_MODEL", "gpt-6.2-astra")
        self.client = None
        if self.provider == "openai":
            if not os.getenv("OPENAI_API_KEY"):
                raise RuntimeError("AI_PROVIDER=openai requires OPENAI_API_KEY. Choose AI_PROVIDER=ollama for local AI.")
            self.client = OpenAI()
        elif self.provider not in {"ollama", "baseline"}:
            raise ValueError("AI_PROVIDER must be ollama, openai, or baseline.")

    @staticmethod
    def _prompt(topic, media_format, research):
        return {
            "topic": topic,
            "format": media_format,
            "research_context": research,
            "requirements": [
                "Create one original Instagram concept and caption.",
                "Do not invent facts, statistics, trends, or claim research that is not in supplied context.",
                "Avoid copyrighted quotations and imitating living creators.",
                "Use a compelling but honest hook.",
                "Return 3-6 relevant hashtags, each beginning with #.",
                "Caption must be under 2200 characters.",
                "Return JSON with hook, angle, caption, hashtags, and sources fields.",
            ],
            "json_schema": {"hook": "string", "angle": "string", "caption": "string",
                            "hashtags": ["#tag"], "sources": [{"title": "string", "url": "https://example.com"}]},
        }

    def _baseline(self, topic, research):
        tag = re.sub(r"[^a-zA-Z0-9_]", "", "".join(w.title() for w in topic.split()))
        hook = f"What most people overlook about {topic}"
        angle = f"One practical lesson about {topic} viewers can use today."
        tags = [f"#{tag}", "#DailyLearning", "#PersonalGrowth", "#CreatorJourney"]
        return {"hook": hook, "angle": angle,
                "caption": f"{hook}\\n\\n{angle}\\n\\nWhat has your experience been? Share your perspective below.\\n\\n{' '.join(tags)}",
                "hashtags": tags, "sources": [], "research_status": research["research_status"], "model": "baseline"}

    def generate(self, topic, media_format, research):
        prompt = self._prompt(topic, media_format, research)
        if self.provider == "baseline":
            return self._baseline(topic, research)

        if self.provider == "ollama":
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={"model": self.model, "prompt": (
                    "You are a careful social media strategist. Return only valid JSON matching this schema. "
                    "Never fabricate facts or sources. Input:\\n" + json.dumps(prompt, ensure_ascii=False)
                ), "format": "json", "stream": False,
                    "options": {"temperature": 0.7}},
                timeout=self.timeout,
            )
            if response.status_code == 404:
                raise RuntimeError(f"Ollama model '{self.model}' may not be installed. Run: ollama pull {self.model}")
            response.raise_for_status()
            try:
                result = json.loads(response.json()["response"])
            except (ValueError, KeyError, TypeError) as exc:
                raise RuntimeError("Ollama returned invalid JSON. Try another model or retry.") from exc
            model_name = self.model
            response_id = None
            research_status = research["research_status"]
        else:
            use_search = os.getenv("OPENAI_WEB_RESEARCH", "false").lower() == "true"
            tools = [{"type": "web_search_preview"}] if use_search else []
            if use_search:
                prompt["requirements"].append("Use web search for current public trend context. Cite source URLs in sources; never invent sources.")
            response = self.client.responses.create(
                model=self.openai_model,
                instructions="You are a careful social media strategist. Return only valid JSON. Never fabricate sources.",
                input=json.dumps(prompt, ensure_ascii=False),
                text={"format": {"type": "json_object"}},
                tools=tools,
                include=["web_search_call.action.sources"] if use_search else [],
                max_output_tokens=1200,
            )
            try:
                result = json.loads(response.output_text)
            except Exception as exc:
                raise RuntimeError("AI response was not valid JSON.") from exc
            model_name, response_id = self.openai_model, response.id
            research_status = "web_search" if use_search else research["research_status"]

        for key in ("hook", "angle", "caption", "hashtags"):
            if key not in result:
                raise RuntimeError(f"AI response missing {key}.")
        if not isinstance(result["hashtags"], list):
            raise RuntimeError("AI hashtags must be a list.")
        return {**result, "research_status": research_status, "model": model_name, "response_id": response_id}


class NicheResearchAgent:
    name = "niche_research"
    def run(self, topic):
        return {"topic": topic.strip(), "research_status": "topic_seed_only",
                "insight": f"Create useful, specific content about {topic.strip()}.", "sources": []}


class IdeationAgent:
    def run(self, generated):
        return {"hook": generated["hook"], "angle": generated["angle"]}


class CaptionAgent:
    def run(self, generated):
        caption = generated["caption"].strip()
        tags = [tag for tag in generated.get("hashtags", []) if isinstance(tag, str) and tag.startswith("#")]
        if tags and not any(tag in caption for tag in tags):
            caption += "\\n\\n" + " ".join(tags[:8])
        return caption


class QualityAgent:
    def run(self, caption, media_url):
        issues = []
        if len(caption) > 2200: issues.append("Caption exceeds Instagram caption limit.")
        if not media_url.startswith("https://"): issues.append("Media URL must be public HTTPS.")
        if len(caption.strip()) < 20: issues.append("Caption is too short to review.")
        return {"passed": not issues, "issues": issues}


class GrowthOrchestrator:
    def run(self, topic, media_url, media_format="IMAGE"):
        fmt = media_format.upper()
        if fmt not in {"IMAGE", "REEL"}: raise ValueError("format must be IMAGE or REEL")
        research = NicheResearchAgent().run(topic)
        generated = ModelAgent().generate(topic, fmt, research)
        idea = IdeationAgent().run(generated)
        caption = CaptionAgent().run(generated)
        quality = QualityAgent().run(caption, media_url)
        if not quality["passed"]: raise ValueError("; ".join(quality["issues"]))
        trace = [
            {"agent": "niche_research", "result": {**research, "research_status": generated["research_status"], "sources": generated.get("sources", [])}},
            {"agent": "ideation", "result": idea},
            {"agent": "caption", "result": {"caption": caption, "hashtags": generated["hashtags"], "model": generated["model"], "response_id": generated.get("response_id")}},
            {"agent": "quality", "result": quality},
        ]
        return {"topic": topic, "format": fmt, "caption": caption, "media_url": media_url, "agent_trace": trace}
