import re

class NicheResearchAgent:
    name = 'niche_research'
    def run(self, topic):
        return {'topic': topic.strip(), 'research_status': 'topic_seed_only',
                'insight': f'Create useful, specific content about {topic.strip()}.'}

class IdeationAgent:
    name = 'ideation'
    def run(self, research):
        topic = research['topic']
        return {'hook': f'What most people overlook about {topic}',
                'angle': f'One practical lesson about {topic} viewers can use today.'}

class CaptionAgent:
    name = 'caption'
    def run(self, topic, idea):
        caption = f"{idea['hook']}\n\n{idea['angle']}\n\nWhat has your experience been? Share your perspective below."
        tag = re.sub(r'[^a-zA-Z0-9_]', '', ''.join(w.title() for w in topic.split()))
        return caption + f'\n\n#{tag} #DailyLearning #PersonalGrowth #CreatorJourney'

class QualityAgent:
    name = 'quality'
    def run(self, caption, media_url):
        issues = []
        if len(caption) > 2200: issues.append('Caption exceeds Instagram caption limit.')
        if not media_url.startswith('https://'): issues.append('Media URL must be public HTTPS.')
        if len(caption.strip()) < 20: issues.append('Caption is too short to review.')
        return {'passed': not issues, 'issues': issues}

class GrowthOrchestrator:
    def run(self, topic, media_url, media_format='IMAGE'):
        research = NicheResearchAgent().run(topic)
        idea = IdeationAgent().run(research)
        caption = CaptionAgent().run(topic, idea)
        quality = QualityAgent().run(caption, media_url)
        if not quality['passed']: raise ValueError('; '.join(quality['issues']))
        fmt = media_format.upper()
        if fmt not in {'IMAGE', 'REEL'}: raise ValueError('format must be IMAGE or REEL')
        trace = [{'agent':'niche_research','result':research}, {'agent':'ideation','result':idea},
                 {'agent':'caption','result':{'caption':caption}}, {'agent':'quality','result':quality}]
        return {'topic':topic, 'format':fmt, 'caption':caption, 'media_url':media_url, 'agent_trace':trace}
