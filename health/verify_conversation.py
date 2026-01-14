import asyncio
import uuid
import logging
from google.adk.runners import Runner
from google.adk.sessions.session import Session
from google.adk.sessions import InMemorySessionService
from google.adk.artifacts import InMemoryArtifactService
from google.genai import types

# Import our components
from health.agent import root_agent
from health.memory_service import ChromaMemoryService

# Configure logging
logging.basicConfig(level=logging.ERROR) # Reduce noise

async def run_conversation():
    print("🤖 Initializing Health Assistant for Conversation Test...")
    
    # Initialize Memory Service
    # Initialize Memory Service
    from health.config import settings
    memory_service = ChromaMemoryService(
        host=settings.CHROMA_HOST, 
        port=settings.CHROMA_PORT,
        collection_name=settings.CHROMA_COLLECTION_NAME
    )
    
    session_service = InMemorySessionService()

    runner = Runner(
        agent=root_agent,
        app_name="HealthAssistTest",
        memory_service=memory_service,
        session_service=session_service,
        artifact_service=InMemoryArtifactService(),
    )

    # Unique user ID for this test run to ensure clean memory context
    test_run_id = str(uuid.uuid4())[:8]
    user_id = f"test_user_{test_run_id}"
    session_id = str(uuid.uuid4())
    
    print(f"👤 User ID: {user_id}")
    print(f"🆔 Session ID: {session_id}")

    session = await session_service.create_session(
        app_name="HealthAssistTest",
        user_id=user_id,
        session_id=session_id
    )

    # Helper to send message and get response
    async def send_message(text):
        print(f"\nYou: {text}")
        
        # Manually search memory (simulating app.py behavior)
        memory_context_str = ""
        try:
            search_res = await memory_service.search_memory(
                app_name="HealthAssistTest",
                user_id=user_id,
                query=text
            )
            if search_res.memories:
                memory_texts = [m.content.parts[0].text for m in search_res.memories if m.content.parts]
                memory_block = "\n".join(memory_texts)
                memory_context_str = f"\n[Relevant Past Context]:\n{memory_block}\n"
        except Exception as e:
            print(f"Memory search failed: {e}")

        full_text = f"{text}\n{memory_context_str}" if memory_context_str else text
        content = types.Content(parts=[types.Part(text=full_text)])
        
        events = runner.run(
            session_id=session_id, 
            user_id=user_id, 
            new_message=content
        )
        
        collected_events = []
        response_text = ""
        for event in events:
            collected_events.append(event)
            if event.content and event.content.parts:
                part_text = event.content.parts[0].text
                print(f"Agent: {part_text}")
                response_text += part_text
        
        # Manually trigger memory save like in app.py
        updated_session = await session_service.get_session(
            app_name="HealthAssistTest",
            user_id=user_id,
            session_id=session_id
        )
        if updated_session:
             if len(updated_session.events) == 0 and collected_events:
                 print(f"   [Debug] Manually adding {len(collected_events)} events to session")
                 updated_session.events.extend(collected_events)
             await memory_service.add_session_to_memory(updated_session)
        
        return response_text

    # --- Conversation Flow ---

    # Session 1: Teach name
    print(f"--- Session 1: {session_id} ---")
    await send_message(f"Hi, my name is {user_id}.")
    
    # Save memory explicitly handled in send_message loop (if configured)
    # Actually send_message helper manually saves
    
    # Session 2: New Session, Same User
    session_id_2 = str(uuid.uuid4())
    print(f"\n--- Session 2: {session_id_2} (New Session) ---")
    
    # Update session_id for the helper closure interactively? 
    # Better to just call runner manually for second turn or update variable
    
    # We need to register the new session
    await session_service.create_session(
        app_name="HealthAssistTest",
        user_id=user_id,
        session_id=session_id_2
    )

    # Manual search for Session 2
    query = "What is my name?"
    print(f"\nYou: {query}")
    
    # DEBUG: Check collection count
    count = memory_service.collection.count()
    print(f"   [Debug] Collection count: {count}")
    
    # DEBUG: Peek at items
    if count > 0:
        peek = memory_service.collection.peek()
        print(f"   [Debug] Peek metadata: {peek['metadatas']}")
    
    memory_context_str = ""
    try:
        search_res = await memory_service.search_memory(
            app_name="HealthAssistTest",
            user_id=user_id,
            query=query
        )
        print(f"   [Debug] Search returned {len(search_res.memories)} memories")
        if search_res.memories:
            memory_texts = [m.content.parts[0].text for m in search_res.memories if m.content.parts]
            memory_block = "\n".join(memory_texts)
            memory_context_str = f"\n[Relevant Past Context]:\n{memory_block}\n"
    except Exception as e:
        print(f"Memory search failed: {e}")

    full_text = f"{query}\n{memory_context_str}" if memory_context_str else query
    content = types.Content(parts=[types.Part(text=full_text)])

    events = runner.run(
        session_id=session_id_2, 
        user_id=user_id, 
        new_message=content
    )
    
    collected_events = []
    response_text = ""
    for event in events:
        collected_events.append(event)
        if event.content and event.content.parts:
            part_text = event.content.parts[0].text
            print(f"Agent: {part_text}")
            response_text += part_text
            
    # Force update session events if missing
    updated_session = await session_service.get_session(
        app_name="HealthAssistTest",
        user_id=user_id,
        session_id=session_id_2
    )
    if updated_session:
        # Check if events are missing (Runner didn't save?)
        if len(updated_session.events) == 0 and collected_events:
            print(f"   [Debug] Manually adding {len(collected_events)} events to session")
            updated_session.events.extend(collected_events)
        await memory_service.add_session_to_memory(updated_session)

    # Verification
    if user_id in response_text:
        print("\n✅ SUCCESS: Agent recalled the name across sessions!")
    else:
        print("\n❌ FAILURE: Agent did not recall the name.")

if __name__ == "__main__":
    asyncio.run(run_conversation())
