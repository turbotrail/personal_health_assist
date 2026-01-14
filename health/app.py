import asyncio
import uuid
import sys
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
# logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def main():
    print("Initializing Health Assistant with ChromaDB Memory...")
    
    # Initialize Memory Service
    from health.config import settings
    memory_service = ChromaMemoryService(
        host=settings.CHROMA_HOST, 
        port=settings.CHROMA_PORT
    )
    
    # Verify memory service connection
    try:
        if not await memory_service.check_connection():
            logger.warning("Could not connect to ChromaDB at startup. Memory features may not work.")
    except Exception as e:
        logger.error(f"Failed to check ChromaDB connection: {e}")

    # Instantiate services explicitly to keep references
    session_service = InMemorySessionService()
    
    # Create the Runner
    # We use the base Runner and provide all services explicitly
    runner = Runner(
        agent=root_agent,
        app_name="HealthAssist",
        memory_service=memory_service,
        session_service=session_service,
        artifact_service=InMemoryArtifactService(),
    )
    
    print("Health Assistant Ready! Type 'exit' to quit.")
    
    # Create a session
    session_id = str(uuid.uuid4())
    user_id = settings.APP_USER_ID
    
    # Register session with the service
    # Note: create_session returns the Session object
    session = await session_service.create_session(
        app_name="HealthAssist",
        user_id=user_id,
        session_id=session_id
    )
    
    # Start the interactive loop
    async with runner:
        while True:
            try:
                user_input = input(f"\nUser ({user_id}): ")
                if user_input.lower() in ["exit", "quit"]:
                    break
                    
                # Construct content object
                # Search Memory for Context
                memory_context_str = ""
                try:
                    search_res = await memory_service.search_memory(
                        app_name="HealthAssist",
                        user_id=user_id,
                        query=user_input
                    )
                    if search_res.memories:
                        memory_texts = [m.content.parts[0].text for m in search_res.memories if m.content.parts]
                        # Deduplicate simple exact matches if needed, but for now just join
                        memory_block = "\n".join(memory_texts)
                        memory_context_str = f"\n[Relevant Past Context]:\n{memory_block}\n"
                except Exception as e:
                    logger.error(f"Memory search failed: {e}")

                full_text = f"{user_input}\n{memory_context_str}" if memory_context_str else user_input
                content = types.Content(parts=[types.Part(text=full_text)])
                
                print("Agent: ", end="", flush=True)
                
                # Execute
                # Runner.run returns a generator of events
                events = runner.run(
                    session_id=session_id, 
                    user_id=user_id, 
                    new_message=content
                )
                
                collected_events = []
                response_text_found = False
                for event in events:
                    collected_events.append(event)
                    # We are looking for the model response event
                    if event.content and event.content.parts:
                        print(event.content.parts[0].text)
                        response_text_found = True
                        
                if not response_text_found:
                    print("[No response text]")
                

                
                # Fetch updated session from service to capture new events/history
                updated_session = await session_service.get_session(
                    app_name="HealthAssist",
                    user_id=user_id,
                    session_id=session_id
                )
                
                # Add session to memory after turn
                if updated_session:
                    # Check if events are missing (Runner didn't save?)
                    if len(updated_session.events) == 0 and collected_events:
                        updated_session.events.extend(collected_events)
                    await memory_service.add_session_to_memory(updated_session)
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"An error occurred: {e}")
                print("\n[Error occurred, please try again]")

if __name__ == "__main__":
    asyncio.run(main())
