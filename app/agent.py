import os
import json
from openai import OpenAI
from dotenv import load_dotenv
from app.tools import TOOLS, get_stock_data, get_company_news, analyze_competitors, calculate_investment_metrics
from app.models import ResearchRequest, ResearchReport, StockData

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

SYSTEM_PROMPT = """You are an expert financial research agent. Your job is to conduct thorough investment research by using your available tools strategically.

Follow this research plan for every request:
1. ALWAYS start by fetching stock data for the main company
2. ALWAYS fetch recent news about the company
3. If include_competitors is true, analyze 2-3 main competitors
4. Calculate investment metrics for deeper analysis
5. Synthesize everything into a structured research report

Be data-driven. Always cite specific numbers from your tool results.
Never make up stock prices or financial data.
Structure your final response as a JSON object matching this exact schema:
{
    "executive_summary": "2-3 sentence overview",
    "key_findings": ["finding 1", "finding 2", "finding 3"],
    "risks": ["risk 1", "risk 2", "risk 3"],
    "opportunities": ["opportunity 1", "opportunity 2", "opportunity 3"],
    "final_recommendation": "Clear buy/hold/sell recommendation with reasoning"
}
"""

def run_tool(tool_name: str, tool_input: dict) -> str:
    """
    Routes tool calls to the correct Python function.
    Returns result as a string for the agent to read.
    """
    print(f"\n🔧 Running tool: {tool_name}")
    print(f"   Input: {tool_input}")

    if tool_name == "get_stock_data":
        result = get_stock_data(**tool_input)
    elif tool_name == "get_company_news":
        result = get_company_news(**tool_input)
    elif tool_name == "analyze_competitors":
        result = analyze_competitors(**tool_input)
    elif tool_name == "calculate_investment_metrics":
        result = calculate_investment_metrics(**tool_input)
    else:
        result = {"error": f"Unknown tool: {tool_name}"}

    print(f"   Result preview: {str(result)[:200]}...")
    return json.dumps(result)


def run_research_agent(request: ResearchRequest):
    """
    The main research agent loop with streaming.
    This is a Python GENERATOR function — it yields chunks of text
    as the agent produces them, instead of waiting for the full response.
    """

    user_message = f"""
    Research Request:
    Company: {request.company}
    Question: {request.question}
    Research Depth: {request.depth.value}
    Include Competitor Analysis: {request.include_competitors}

    Please conduct thorough research and provide a structured report.
    """

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message}
    ]

    print(f"\n{'='*50}")
    print(f"Starting research: {request.company}")
    print(f"Question: {request.question}")
    print(f"{'='*50}")

    # ── PHASE 1: AGENTIC TOOL-CALLING LOOP (non-streaming) ──
    # We run tools first without streaming because tool calls
    # need to complete before we can stream the final answer
    while True:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            max_tokens=2000
        )

        message = response.choices[0].message
        stop_reason = response.choices[0].finish_reason

        print(f"\nAgent decision: {stop_reason}")

        if stop_reason == "tool_calls":
            # Add agent's decision to history
            messages.append(message)

            # Run each tool the agent requested
            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                tool_input = json.loads(tool_call.function.arguments)

                result = run_tool(tool_name, tool_input)

                # Send result back to agent
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result
                })

        elif stop_reason == "stop":
            # Agent has finished tool calling
            # Now extract stock data for structured response
            print("\n✅ Tool calling complete. Starting streaming response...")
            break

    # ── PHASE 2: STREAMING FINAL RESPONSE ──
    # Now we ask the agent to write its final report
    # This time we use stream=True so tokens come back word by word
    messages.append({
        "role": "user",
        "content": "Now provide your complete structured research report as valid JSON."
    })

    # yield = this is what makes it a generator
    # Instead of returning one big response, we yield small chunks
    yield "data: 🔍 Research complete. Generating report...\n\n"

    collected_response = ""

    stream = client.chat.completions.create(
        model="gpt-4o",
        messages=messages,
        max_tokens=2000,
        stream=True  # ← THIS is what enables streaming
    )

    # As each chunk arrives, yield it immediately to the client
    for chunk in stream:
        delta = chunk.choices[0].delta
        if delta.content:
            token = delta.content
            collected_response += token
            # Send each token as a Server-Sent Event
            yield f"data: {token}\n\n"

    # ── PHASE 3: PARSE AND YIELD STRUCTURED RESULT ──
    # After streaming is done, parse the JSON and yield
    # a final structured summary
    print("\n📊 Parsing structured response...")

    try:
        # Clean the response in case model wrapped it in markdown
        clean = collected_response.strip()
        if "```json" in clean:
            clean = clean.split("```json")[1].split("```")[0].strip()
        elif "```" in clean:
            clean = clean.split("```")[1].split("```")[0].strip()

        parsed = json.loads(clean)

        yield f"\n\ndata: ---STRUCTURED_REPORT_START---\n\n"
        yield f"data: {json.dumps(parsed)}\n\n"
        yield f"data: ---STRUCTURED_REPORT_END---\n\n"

    except json.JSONDecodeError:
        yield f"data: [Report parsing note: Raw response streamed above]\n\n"

    yield "data: [DONE]\n\n"
    print("✅ Research complete!")