"""Composable growth agents with an optional live OpenAI Responses API backend."""
import json, os, re
from openai import OpenAI

class ModelAgent:
    def __init__(self):
        self.enabled=bool(os.getenv("OPENAI_API_KEY"))
        self.model=os.getenv("OPENAI_MODEL","gpt-6.2-astra")
        self.client=OpenAI() if self.enabled else None

    def generate(self, topic, media_format, research):
        if not self.enabled:
            idea={"hook":f"What most people overlook about {topic}",
                  "angle":f"One practical lesson about {topic} viewers can use today."}
            tag=re.sub(r"[^a-zA-Z0-9_]","", "".join(w.title() for w in topic.split()))
            return {"hook":idea["hook"],"angle":idea["angle"],
                    "caption":f"{idea['hook']}\\n\\n{idea['angle']}\\n\\nWhat has your experience been? Share your perspective below.\\n\\n#{tag} #DailyLearning #PersonalGrowth #CreatorJourney",
                    "hashtags":[f"#{tag}","#DailyLearning","#PersonalGrowth","#CreatorJourney"],
                    "research_status":research["research_status"],"model":"baseline"}
        prompt={
          "topic":topic,"format":media_format,"research_context":research,
          "requirements":["Create one original Instagram concept and caption.","Do not invent facts, statistics, trends, or claim research that is not in the supplied context.",
          "Avoid copyrighted quotations and imitating living creators.","Use a compelling but honest hook.","Return 3-6 relevant hashtags, each beginning with #.",
          "Caption must be under 2200 characters."],
          "json_schema":{"hook":"string","angle":"string","caption":"string","hashtags":["#tag"],"sources":[{"title":"string","url":"https://example.com"}]}
        }
        use_search=os.getenv("OPENAI_WEB_RESEARCH","false").lower()=="true"
        tools=[{"type":"web_search_preview"}] if use_search else []
        if use_search:
            prompt["requirements"].append("Use web search for current public trend context. Cite source URLs in the sources array; never invent sources.")
        response=self.client.responses.create(
          model=self.model,
          instructions="You are a careful social media strategist. Return only valid JSON matching the requested fields. Distinguish supplied research from assumptions. Never fabricate sources.",
          input=json.dumps(prompt,ensure_ascii=False),
          text={"format":{"type":"json_object"}},
          tools=tools,
          include=["web_search_call.action.sources"] if use_search else [],
          max_output_tokens=1200
        )
        try: result=json.loads(response.output_text)
        except Exception as exc: raise RuntimeError("AI response was not valid JSON.") from exc
        for key in ("hook","angle","caption","hashtags"):
            if key not in result: raise RuntimeError(f"AI response missing {key}.")
        if not isinstance(result["hashtags"],list): raise RuntimeError("AI hashtags must be a list.")
        return {**result,"research_status":"web_search" if use_search else research["research_status"],"model":self.model,"response_id":response.id}

class NicheResearchAgent:
    name="niche_research"
    def run(self, topic):
        return {"topic":topic.strip(),"research_status":"topic_seed_only",
                "insight":f"Create useful, specific content about {topic.strip()}.",
                "sources":[]}

class IdeationAgent:
    name="ideation"
    def run(self, generated):
        return {"hook":generated["hook"],"angle":generated["angle"]}

class CaptionAgent:
    name="caption"
    def run(self, generated):
        caption=generated["caption"].strip()
        tags=[tag for tag in generated.get("hashtags",[]) if isinstance(tag,str) and tag.startswith("#")]
        if tags and not any(tag in caption for tag in tags):
            caption += "\\n\\n" + " ".join(tags[:8])
        return caption

class QualityAgent:
    name="quality"
    def run(self, caption, media_url):
        issues=[]
        if len(caption)>2200: issues.append("Caption exceeds Instagram caption limit.")
        if not media_url.startswith("https://"): issues.append("Media URL must be public HTTPS.")
        if len(caption.strip())<20: issues.append("Caption is too short to review.")
        return {"passed":not issues,"issues":issues}

class GrowthOrchestrator:
    def run(self, topic, media_url, media_format="IMAGE"):
        fmt=media_format.upper()
        if fmt not in {"IMAGE","REEL"}: raise ValueError("format must be IMAGE or REEL")
        research=NicheResearchAgent().run(topic)
        generated=ModelAgent().generate(topic,fmt,research)
        idea=IdeationAgent().run(generated)
        caption=CaptionAgent().run(generated)
        quality=QualityAgent().run(caption,media_url)
        if not quality["passed"]: raise ValueError("; ".join(quality["issues"]))
        trace=[{"agent":"niche_research","result":{**research,"research_status":generated["research_status"],"sources":generated.get("sources",[])}},
               {"agent":"ideation","result":idea},
               {"agent":"caption","result":{"caption":caption,"hashtags":generated["hashtags"],"model":generated["model"],"response_id":generated.get("response_id")}},
               {"agent":"quality","result":quality}]
        return {"topic":topic,"format":fmt,"caption":caption,"media_url":media_url,"agent_trace":trace}
