from bson import ObjectId
from datetime import datetime
from app.core.database import get_db
from app.services.script_generator import generate_script
from app.core.config import settings

async def create_agent(user_id: str, payload: dict, db) -> dict:
    """Full agent creation pipeline."""
    try:
        print(f"DEBUG - Creating agent with payload: {payload}")
        print(f"DEBUG - Language from payload: '{payload.get('language', 'NOT_PROVIDED')}'")
        print(f"DEBUG - Tone from payload: '{payload.get('tone', 'NOT_PROVIDED')}'")
        
        # Get business info from business_profiles collection, not users
        user = await db.users.find_one({"_id": ObjectId(user_id)})
        if not user:
            raise Exception(f"User {user_id} not found")
        
        # Find the business profile for this user
        business_profile = await db.business_profiles.find_one({"user_id": ObjectId(user_id)})
        if business_profile:
            biz_name = business_profile.get("business_name", "neha coaching classes")
            biz_type = business_profile.get("business_type", "Education")
            print(f"DEBUG - Found business profile: {biz_name}, {biz_type}")
        else:
            # Fallback to user data if no business profile, or use correct business name
            biz_name = user.get("business_name", "neha coaching classes")
            biz_type = user.get("business_type", "Education")
            print(f"DEBUG - Using fallback business data: {biz_name}, {biz_type}")
        
        print(f"DEBUG - Final business info: {biz_name}, {biz_type}")

        # Generate agent ID by finding the highest existing number for this user
        prefix = biz_name.replace(" ", "")[:3].upper()
        
        # Find all agents for this user with the same prefix
        existing_agents = await db.agents.find(
            {"user_id": user_id, "agent_id": {"$regex": f"^AGT-{prefix}-"}}
        ).to_list(length=None)
        
        # Extract numbers from existing agent IDs and find the max
        max_number = 0
        for agent in existing_agents:
            agent_id_str = agent.get("agent_id", "")
            # Extract number from AGT-BIS-001 format
            try:
                number = int(agent_id_str.split("-")[-1])
                max_number = max(max_number, number)
            except (ValueError, IndexError):
                continue
        
        # Generate new agent ID with next number
        agent_id = f"AGT-{prefix}-{str(max_number + 1).zfill(3)}"
        
        print(f"DEBUG - Generated agent_id: {agent_id} (found {len(existing_agents)} existing agents, max number: {max_number})")

        # Generate script via Azure OpenAI
        print("DEBUG - Generating script...")
        print(f"DEBUG - Passing business name: '{biz_name}' to script generator")
        
        # Get language and tone from payload with proper defaults
        selected_language = payload.get("language", "English")
        selected_tone = payload.get("tone", "Friendly")
        
        print(f"DEBUG - Using language: '{selected_language}', tone: '{selected_tone}'")
        
        script = await generate_script(
            biz_name=biz_name, biz_type=biz_type,
            campaign=payload["campaign_name"], goal=payload["goal_text"],
            language=selected_language,
            tone=selected_tone,
        )
        print(f"DEBUG - Script generated successfully: {len(script)} characters")
        print(f"DEBUG - Script preview: {script[:200]}...")

        doc = {
            "agent_id":        agent_id,
            "user_id":         user_id,
            "campaign_name":   payload["campaign_name"],
            "goal_text":       payload["goal_text"],
            "script":          script,
            "language":        selected_language,
            "tone":            selected_tone,
            "voice_engine":    payload.get("voice_engine", "azure_speech"),
            "voice_id":        payload.get("voice_id", "hi-IN-SwaraNeural"),
            "status":          "ready",
            "total_leads":     0,
            "retry_count":     3,
            "fallback_channel":"whatsapp",
            "call_schedule":   payload.get("call_schedule", {"start_time":"09:00","end_time":"20:00","timezone":"Asia/Kolkata"}),
            "created_at":      datetime.utcnow(),
            "launched_at":     None,
        }
        
        print(f"DEBUG - Agent document to be saved: language='{doc['language']}', tone='{doc['tone']}'")
        print("DEBUG - Inserting agent into database...")
        result = await db.agents.insert_one(doc)
        doc["_id"] = str(result.inserted_id)
        print(f"DEBUG - Agent created successfully with ID: {doc['_id']}")
        return doc
        
    except Exception as e:
        print(f"DEBUG - Agent creation failed: {str(e)}")
        raise Exception(f"Agent creation failed: {str(e)}")

async def launch_agent(agent_id: str, user_id: str, db):
    """Start the calling campaign for an agent."""
    print(f"DEBUG - Launching agent {agent_id} for user {user_id}")
    
    agent = await db.agents.find_one({"agent_id": agent_id, "user_id": user_id})
    if not agent:
        raise ValueError("Agent not found")

    leads = await db.leads.find({"agent_id": agent_id, "status": "queued"}).to_list(length=None)
    print(f"DEBUG - Found {len(leads)} queued leads for agent {agent_id}")
    
    if not leads:
        raise ValueError("No leads found for this agent")

    # Update agent status
    await db.agents.update_one(
        {"agent_id": agent_id},
        {"$set": {"status": "running", "launched_at": datetime.utcnow(), "total_leads": len(leads)}}
    )
    print(f"DEBUG - Updated agent status to running")

    # Queue each lead as a Celery task
    from app.tasks.call_tasks import process_call_queue
    queued_count = 0
    
    for lead in leads:
        try:
            # Queue the call task
            task = process_call_queue.delay(str(lead["_id"]), agent_id, user_id)
            print(f"DEBUG - Queued call task {task.id} for lead {lead['name']} ({lead['phone']})")
            queued_count += 1
        except Exception as e:
            print(f"ERROR - Failed to queue call for lead {lead['_id']}: {e}")

    print(f"DEBUG - Successfully queued {queued_count} call tasks")
    return {"queued": queued_count}
