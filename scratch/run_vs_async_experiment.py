import asyncio, os, sys
from dotenv import load_dotenv
from pathlib import Path; load_dotenv(Path(__file__).resolve().parents[1] / ".env")
from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from langfuse import get_client, propagate_attributes
from openinference.instrumentation.google_adk import GoogleADKInstrumentor

def say_hello() -> dict:
    return {"greeting": "Hello Langfuse"}

async def main():
    lf = get_client(); assert lf.auth_check()
    GoogleADKInstrumentor().instrument()
    agent = Agent(name="hello_agent", model=os.environ.get("GEMINI_MODEL", "gemini-3.5-flash"),
                  instruction="Always greet the user by calling the say_hello tool, then reply with its greeting.", tools=[say_hello])
    svc = InMemorySessionService(); runner = Runner(agent=agent, app_name="exp_app", session_service=svc)
    msg = types.Content(role="user", parts=[types.Part(text="hi")])
    for sid in ("s-sync", "s-async"):
        await svc.create_session(app_name="exp_app", user_id="03868", session_id=sid)
    # A: run() (sync)
    with propagate_attributes(trace_name="exp-sync-run", tags=["exp-run-vs-async", "sync"], metadata={"example": "sync"}):
        for ev in runner.run(user_id="03868", session_id="s-sync", new_message=msg):
            if ev.is_final_response(): print("sync done", flush=True)
    # B: run_async()
    with propagate_attributes(trace_name="exp-async-run", tags=["exp-run-vs-async", "async"], metadata={"example": "async"}):
        async for ev in runner.run_async(user_id="03868", session_id="s-async", new_message=msg):
            if ev.is_final_response(): print("async done", flush=True)
    lf.flush(); print("flushed", flush=True)
asyncio.run(main())
