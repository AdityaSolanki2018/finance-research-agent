from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from app.models import ResearchRequest, ResearchDepth
from app.agent import run_research_agent

app = FastAPI(
    title="AI Finance Research Agent",
    description="An agentic AI that conducts real-time stock research using tool-calling and streaming",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.get("/")
def root():
    return {
        "message": "AI Finance Research Agent is running",
        "status": "healthy",
        "endpoints": {
            "research": "POST /research",
            "quick_research": "GET /quick-research/{ticker}",
            "docs": "GET /docs"
        }
    }

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.post("/research")
def research_stock(request: ResearchRequest):
    """
    Main endpoint. Streams the research report back token by token.
    """
    try:
        return StreamingResponse(
            run_research_agent(request),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no"
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

from fastapi.responses import HTMLResponse

@app.get("/demo", response_class=HTMLResponse)
def demo_page():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>AI Finance Research Agent</title>
        <style>
            body { font-family: Arial, sans-serif; max-width: 800px; margin: 40px auto; padding: 20px; background: #0f0f0f; color: #e0e0e0; }
            h1 { color: #00d4aa; }
            input, select { width: 100%; padding: 10px; margin: 8px 0; background: #1e1e1e; color: #e0e0e0; border: 1px solid #333; border-radius: 6px; font-size: 14px; }
            button { background: #00d4aa; color: black; padding: 12px 24px; border: none; border-radius: 6px; cursor: pointer; font-size: 16px; font-weight: bold; width: 100%; margin-top: 10px; }
            button:hover { background: #00b894; }
            #output { background: #1e1e1e; padding: 20px; border-radius: 8px; margin-top: 20px; min-height: 200px; white-space: pre-wrap; line-height: 1.6; border: 1px solid #333; font-size: 14px; }
            #status { color: #00d4aa; font-size: 13px; margin-top: 8px; }
            .label { color: #888; font-size: 13px; margin-top: 12px; }
        </style>
    </head>
    <body>
        <h1>🤖 AI Finance Research Agent</h1>
        <p style="color:#888">Powered by GPT-4o + Real-time Stock Data + Streaming</p>

        <div class="label">Company or Ticker</div>
        <input id="company" type="text" placeholder="e.g. NVIDIA or NVDA" value="NVIDIA" />

        <div class="label">Your Question</div>
        <input id="question" type="text" placeholder="e.g. Should I invest in NVIDIA?" value="Should I invest in NVIDIA given the current AI boom?" />

        <div class="label">Research Depth</div>
        <select id="depth">
            <option value="quick">Quick</option>
            <option value="detailed" selected>Detailed</option>
            <option value="comprehensive">Comprehensive</option>
        </select>

        <button onclick="startResearch()">🔍 Run Research</button>
        <div id="status"></div>
        <div id="output">Your research report will appear here...</div>

        <script>
            async function startResearch() {
                const company = document.getElementById('company').value;
                const question = document.getElementById('question').value;
                const depth = document.getElementById('depth').value;
                const output = document.getElementById('output');
                const status = document.getElementById('status');

                output.textContent = '';
                status.textContent = '⏳ Agent is researching...';

                const response = await fetch('/research', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        company: company,
                        question: question,
                        depth: depth,
                        include_competitors: true
                    })
                });

                const reader = response.body.getReader();
                const decoder = new TextDecoder();
                let structured = '';
                let capturing = false;

                while (true) {
                    const { done, value } = await reader.read();
                    if (done) break;

                    const chunk = decoder.decode(value);
                    const lines = chunk.split('\\n');

                    for (const line of lines) {
                        if (line.startsWith('data: ')) {
                            const content = line.slice(6);

                            if (content === '[DONE]') {
                                status.textContent = '✅ Research complete!';
                                break;
                            }

                            if (content === '---STRUCTURED_REPORT_START---') {
                                capturing = true;
                                continue;
                            }

                            if (content === '---STRUCTURED_REPORT_END---') {
                                capturing = false;
                                try {
                                    const parsed = JSON.parse(structured.replace('data: ', '').trim());
                                    output.textContent += '\\n\\n━━━ STRUCTURED REPORT ━━━\\n';
                                    output.textContent += '📋 EXECUTIVE SUMMARY\\n' + parsed.executive_summary + '\\n\\n';
                                    output.textContent += '🔑 KEY FINDINGS\\n' + parsed.key_findings.map(f => '• ' + f).join('\\n') + '\\n\\n';
                                    output.textContent += '⚠️ RISKS\\n' + parsed.risks.map(r => '• ' + r).join('\\n') + '\\n\\n';
                                    output.textContent += '🚀 OPPORTUNITIES\\n' + parsed.opportunities.map(o => '• ' + o).join('\\n') + '\\n\\n';
                                    output.textContent += '💡 RECOMMENDATION\\n' + parsed.final_recommendation;
                                } catch(e) {}
                                continue;
                            }

                            if (capturing) {
                                structured += content;
                                continue;
                            }

                            if (content && !content.includes('---')) {
                                output.textContent += content;
                            }
                        }
                    }
                }
            }
        </script>
    </body>
    </html>
    """

@app.get("/quick-research/{ticker}")
def quick_research(ticker: str):
    """
    Convenience endpoint. Just pass a ticker in the URL.
    Great for demos - easy to show in a browser.
    Example: GET /quick-research/NVDA
    """
    request = ResearchRequest(
        company=ticker.upper(),
        question=f"Should I invest in {ticker.upper()} right now?",
        depth=ResearchDepth.QUICK,
        include_competitors=False
    )
    try:
        return StreamingResponse(
            run_research_agent(request),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no"
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))