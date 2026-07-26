from openai import AsyncOpenAI
from app.config import get_settings

settings = get_settings()


class IntelligenceAnalyzer:
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None

    async def analyze_scraped_content(self, scrape_results: list[dict], competitor_name: str) -> dict:
        combined_content = "\n\n---\n\n".join([
            f"[{r.get('page_type', 'unknown').upper()}] {r.get('title', 'Untitled')}\nURL: {r.get('url', '')}\n\n{r.get('content', '')[:3000]}"
            for r in scrape_results
        ])

        prompt = f"""You are a competitive intelligence analyst. Analyze the following scraped web content from competitor "{competitor_name}" and provide detailed intelligence.

SCRAPED CONTENT:
{combined_content[:12000]}

Provide your analysis in the following JSON format:
{{
    "summary": "Executive summary of key findings",
    "pricing_intel": "Analysis of pricing strategy, tiers, and changes",
    "feature_intel": "Analysis of product features, announcements, and roadmap signals",
    "messaging_intel": "Analysis of brand messaging, positioning, and target audience",
    "trend_signals": "Key trends, shifts, and signals to watch"
}}
"""
        return await self._call_llm(prompt)

    async def analyze_transcription(self, transcription: dict, competitor_name: str) -> dict:
        full_text = transcription.get("full_text", "")[:15000]

        prompt = f"""You are a competitive intelligence analyst. Analyze the following transcribed content from competitor "{competitor_name}" (webinar, podcast, or video).

TRANSCRIPTION:
{full_text}

Provide your analysis in the following JSON format:
{{
    "summary": "Executive summary of key points discussed",
    "pricing_intel": "Any mentions of pricing, plans, or monetization",
    "feature_intel": "Features discussed, announced, or hinted at",
    "messaging_intel": "How they position themselves, key talking points",
    "trend_signals": "Strategic direction, future plans, market signals"
}}
"""
        return await self._call_llm(prompt)

    async def generate_full_report(self, competitor_name: str, scrape_data: list[dict], transcription_data: list[dict]) -> dict:
        scrape_text = "\n\n".join([
            f"[{r.get('page_type', 'unknown')}] {r.get('title', 'Untitled')}\n{r.get('content', '')[:2000]}"
            for r in scrape_data
        ]) if scrape_data else "No scraped data available."

        transcribe_text = "\n\n".join([
            f"[{t.get('source_type', 'unknown')}] {t.get('title', 'Untitled')}\n{t.get('full_text', '')[:3000]}"
            for t in transcription_data
        ]) if transcription_data else "No transcription data available."

        prompt = f"""You are a senior competitive intelligence analyst. Generate a comprehensive competitive intelligence report for "{competitor_name}".

WEB SCRAPING DATA:
{scrape_text[:10000]}

TRANSCRIPTION DATA:
{transcribe_text[:10000]}

Generate a detailed report in JSON format:
{{
    "title": "Competitive Intelligence Report: {competitor_name}",
    "summary": "2-3 paragraph executive summary",
    "pricing_intel": "Detailed pricing analysis with specifics from the data",
    "feature_intel": "Feature analysis, comparisons, and roadmap signals",
    "messaging_intel": "Brand positioning, messaging themes, target audience analysis",
    "trend_signals": "Market trends, strategic signals, recommended actions"
}}
"""
        return await self._call_llm(prompt)

    async def _call_llm(self, prompt: str) -> dict:
        if not self.client:
            return self._fallback_analysis(prompt)

        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are an expert competitive intelligence analyst. Always respond with valid JSON."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                response_format={"type": "json_object"},
            )
            import json
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            return {
                "summary": f"Analysis failed: {str(e)}",
                "pricing_intel": "Unable to generate",
                "feature_intel": "Unable to generate",
                "messaging_intel": "Unable to generate",
                "trend_signals": "Unable to generate",
            }

    def _fallback_analysis(self, prompt: str) -> dict:
        return {
            "summary": "AI analysis requires OPENAI_API_KEY to be configured. Content has been collected and stored.",
            "pricing_intel": "Configure OpenAI API key for automated pricing analysis.",
            "feature_intel": "Configure OpenAI API key for automated feature analysis.",
            "messaging_intel": "Configure OpenAI API key for automated messaging analysis.",
            "trend_signals": "Configure OpenAI API key for automated trend detection.",
        }
