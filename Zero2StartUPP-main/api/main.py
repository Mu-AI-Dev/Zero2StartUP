from fastapi import FastAPI
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse
import json
import uuid
import datetime
from graph.orchestrator import build_graph
from fastapi.middleware.cors import CORSMiddleware
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
import os

app = FastAPI(title="Zero2StartUPP API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

graph = build_graph()

# --- Pydantic Models ---
class AnalyzeRequest(BaseModel):
    idea: str

class ChatRequest(BaseModel):
    question: str
    report_context: dict

def serialize_state(state):
    res = {}
    for k, v in state.items():
        if hasattr(v, "model_dump"):
            res[k] = v.model_dump()
        else:
            res[k] = v
    return res

# --- Endpoints ---
@app.post("/api/v1/analyze")
async def analyze(req: AnalyzeRequest):
    run_id = str(uuid.uuid4())
    input_state = {"idea": req.idea, "run_id": run_id}
    final_state = graph.invoke(input_state)
    return serialize_state(final_state)

@app.post("/api/v1/analyze/stream")
async def analyze_stream(req: AnalyzeRequest):
    run_id = str(uuid.uuid4())
    input_state = {"idea": req.idea, "run_id": run_id}

    async def event_generator():
        try:
            async for output in graph.astream(input_state):
                for node_name, state_update in output.items():
                    events = state_update.get("events", [])
                    for ev in events:
                        yield {
                            "event": ev.get("event", "custom_event"),
                            "data": json.dumps(ev)
                        }

                    yield {
                        "event": "node_completed",
                        "data": json.dumps({
                            "step": node_name,
                            "status": "completed",
                            "timestamp": datetime.datetime.now().isoformat()
                        })
                    }

            final_state = graph.invoke(input_state)
            yield {
                "event": "final_result",
                "data": json.dumps({
                    "status": "completed",
                    "data": serialize_state(final_state)
                })
            }

        except Exception as e:
            yield {
                "event": "error",
                "data": json.dumps({
                    "step": "unknown",
                    "message": str(e),
                    "timestamp": datetime.datetime.now().isoformat()
                })
            }

    return EventSourceResponse(event_generator())

# --- NEW: Chatbot Endpoint ---
@app.post("/api/v1/chat")
async def chat_with_report(req: ChatRequest):
    try:
        # Initialize Groq LLM
        # Make sure MODEL_NAME is defined in your config.py, otherwise fallback to standard model
        llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0.5) 
        
        # Format the context strictly
        context_str = json.dumps(req.report_context, indent=2, ensure_ascii=False)
        
        # System instructions
        system_prompt = (
            "You are an expert Startup Advisor and AI Co-Founder. "
            "The user has just generated a business plan for their startup idea. "
            "Use the provided 'Business Plan Context' to answer the user's questions specifically about their startup. "
            "If they ask about general business terms (like TAM, SAM, SOM, BMC), explain it simply in relation to their idea. "
            "Keep your answers concise, actionable, and encouraging. Respond in the same language the user asks.\n\n"
            f"--- Business Plan Context ---\n{context_str}"
        )
        
        # Invoke LLM
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=req.question)
        ]
        
        response = llm.invoke(messages)
        return {"answer": response.content}
        
    except Exception as e:
        return {"answer": f"Sorry, I encountered an error: {str(e)}"}