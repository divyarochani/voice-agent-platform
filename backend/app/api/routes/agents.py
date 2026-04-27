from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from app.core.auth import get_current_user
from app.core.database import get_db
from app.models.agent import AgentCreate
from app.services.agent_factory import create_agent, launch_agent
from bson import ObjectId
from datetime import datetime
import json

router = APIRouter(prefix="/api/agents", tags=["agents"])

@router.post("")
async def create(request: Request, data: AgentCreate, current_user=Depends(get_current_user), db=Depends(get_db)):
    try:
        # Log the raw request body for debugging
        body = await request.body()
        print(f"DEBUG - Raw request body: {body.decode()}")
        print(f"DEBUG - Parsed data: {data}")
        print(f"DEBUG - Data dict: {data.dict()}")
    except Exception as e:
        print(f"DEBUG - Error reading request: {e}")
    
    print(f"DEBUG - Agent creation data: {data}")
    
    if db is None:
        # Development mode - return mock agent
        return {
            "_id": "dev_agent_123",
            "name": data.campaign_name,  # Fixed: use campaign_name from model
            "campaign": data.campaign_name,
            "goal_text": data.goal_text,
            "language": data.language,
            "tone": data.tone,
            "voice_engine": data.voice_engine,
            "status": "created",
            "user_id": current_user["_id"],
            "leads_count": 0,
            "interested_count": 0
        }
    
    try:
        agent = await create_agent(current_user["_id"], data.dict(), db)
        print(f"DEBUG - Agent created successfully: {agent['_id']}")
        
        # Automatically associate leads with this agent and launch calling
        # Find leads that need to be associated (including temp_agent_id leads)
        leads_query = {
            "user_id": current_user["_id"],
            "$or": [
                {"agent_id": {"$exists": False}},
                {"agent_id": None},
                {"agent_id": "temp_agent_id"}  # Include leads with temporary ID
            ]
        }
        leads = await db.leads.find(leads_query).to_list(length=None)
        print(f"DEBUG - Found {len(leads)} unassociated leads for user")
        
        if leads:
            # Associate all unassociated user's leads with this agent
            result = await db.leads.update_many(
                leads_query,
                {"$set": {"agent_id": agent["agent_id"], "status": "queued"}}
            )
            print(f"DEBUG - Associated {result.modified_count} leads with agent {agent['agent_id']}")
            
            # Automatically launch the agent (start calling)
            print(f"DEBUG - Auto-launching agent {agent['agent_id']} with {len(leads)} leads")
            
            try:
                from app.services.agent_factory import launch_agent
                launch_result = await launch_agent(agent["agent_id"], current_user["_id"], db)
                print(f"DEBUG - Auto-launch successful: {launch_result}")
                
                agent["auto_launched"] = True
                agent["queued_calls"] = launch_result.get("queued", 0)
                
            except Exception as launch_error:
                print(f"DEBUG - Auto-launch failed: {launch_error}")
                agent["auto_launched"] = False
        else:
            print("DEBUG - No leads found, agent created but not launched")
            agent["auto_launched"] = False
        
        return agent
        
    except Exception as e:
        print(f"DEBUG - Agent creation error: {e}")
        raise HTTPException(500, f"Failed to create agent: {str(e)}")

@router.get("")
async def list_agents(current_user=Depends(get_current_user), db=Depends(get_db)):
    print(f"DEBUG - list_agents called for user: {current_user.get('_id', 'unknown')}")
    print(f"DEBUG - Database available: {db is not None}")
    
    if db is None:
        # Development mode - return mock agents
        print("DEBUG - Returning mock agents (development mode)")
        return {"agents": [
            {
                "_id": "dev_agent_123",
                "agent_id": "AGT-DEV-001",
                "campaign_name": "Demo Campaign",
                "name": "Demo Agent",
                "status": "ready",
                "user_id": current_user["_id"],
                "leads_count": 100,
                "interested_count": 25,
                "voice_engine": "openai",
                "language": "hinglish"
            }
        ]}
    
    agents = await db.agents.find({"user_id": current_user["_id"]}).sort("created_at", -1).to_list(length=100)
    print(f"DEBUG - Found {len(agents)} agents in database for user {current_user['_id']}")
    
    for a in agents:
        a["_id"] = str(a["_id"])
        # Attach lead counts using the agent_id string (not MongoDB _id)
        agent_string_id = a.get("agent_id", "")
        print(f"DEBUG - Processing agent {agent_string_id}")
        a["leads_count"]      = await db.leads.count_documents({"agent_id": agent_string_id})
        a["interested_count"] = await db.leads.count_documents({"agent_id": agent_string_id, "outcome": "interested"})
        print(f"DEBUG - Agent {agent_string_id}: {a['leads_count']} leads, {a['interested_count']} interested")
    
    print(f"DEBUG - Returning agents: {agents}")
    return {"agents": agents}

@router.get("/{agent_id}")
async def get_agent(agent_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    if db is None:
        # Development mode - return mock agent
        return {
            "_id": agent_id,
            "name": "Demo Agent",
            "campaign": "Demo Campaign",
            "status": "ready",
            "user_id": current_user["_id"],
            "script": "Demo script content...",
            "voice_engine": "openai",
            "language": "hinglish"
        }
    
    a = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
    if not a:
        raise HTTPException(404, "Agent not found")
    a["_id"] = str(a["_id"])
    return a

@router.put("/{agent_id}/launch")
async def launch(agent_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    if db is None:
        # Development mode
        return {"status": "launched", "message": "Agent launched in development mode"}
    
    print(f"DEBUG - Launching agent: {agent_id}")
    
    # Check if agent exists (agent_id is the MongoDB _id)
    agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
    if not agent:
        raise HTTPException(404, "Agent not found")
    
    # Get the actual agent_id string (like AGT-NEH-005)
    agent_string_id = agent.get("agent_id", "")
    print(f"DEBUG - Agent string ID: {agent_string_id}")
    
    # Find leads for this user (and associate them with this agent if not already)
    # Include leads with temp_agent_id that need to be reassociated
    unassociated_query = {
        "user_id": current_user["_id"],
        "$or": [
            {"agent_id": {"$exists": False}},
            {"agent_id": None},
            {"agent_id": "temp_agent_id"}  # Include leads with temporary ID
        ]
    }
    unassociated_leads = await db.leads.find(unassociated_query).to_list(length=None)
    print(f"DEBUG - Found {len(unassociated_leads)} unassociated leads for user")
    
    # Update leads to be associated with this agent using the agent_id string
    if unassociated_leads:
        # Associate unassigned leads with this agent
        result = await db.leads.update_many(
            unassociated_query,
            {"$set": {"agent_id": agent_string_id, "status": "queued"}}
        )
        print(f"DEBUG - Associated {result.modified_count} leads with agent {agent_string_id}")
    
    # Get updated leads count using the agent_id string (include both queued and calling)
    queued_leads = await db.leads.count_documents({"agent_id": agent_string_id, "status": {"$in": ["queued", "calling"]}})
    already_calling = await db.leads.count_documents({"agent_id": agent_string_id, "status": "calling"})
    print(f"DEBUG - {queued_leads} total leads for agent {agent_string_id} ({already_calling} already calling)")
    
    if queued_leads == 0:
        raise HTTPException(400, "No leads found to call. Please upload leads first.")
    
    # If leads are already calling, just return success
    if already_calling > 0:
        return {"status": "launched", "queued": already_calling, "message": f"Agent already running with {already_calling} leads"}
    
    try:
        # Use the agent_id string for launching
        result = await launch_agent(agent_string_id, current_user["_id"], db)
        return {"status": "launched", "queued": result["queued"], "message": f"Started calling {result['queued']} leads"}
    except Exception as e:
        print(f"DEBUG - Launch error: {e}")
        raise HTTPException(400, f"Launch failed: {str(e)}")

@router.put("/{agent_id}/pause")
async def pause(agent_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    if db is None:
        # Development mode
        return {"status": "paused", "message": "Agent paused in development mode"}
    
    # Get current agent status
    agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
    if not agent:
        raise HTTPException(404, "Agent not found")
    
    # Toggle between paused and running
    current_status = agent.get("status", "ready")
    new_status = "running" if current_status == "paused" else "paused"
    
    await db.agents.update_one(
        {"_id": ObjectId(agent_id), "user_id": current_user["_id"]}, 
        {"$set": {"status": new_status}}
    )
    
    return {"status": new_status, "message": f"Agent {new_status}"}

@router.get("/{agent_id}/stats")
async def stats(agent_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    if db is None:
        # Development mode - return mock stats
        return {
            "total": 100,
            "called": 75,
            "interested": 25,
            "not_interested": 30,
            "callback": 10,
            "no_answer": 10
        }
    
    # Get the agent to find the correct agent_id string
    agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
    if not agent:
        raise HTTPException(404, "Agent not found")
    
    # Use the agent_id string for lead queries
    agent_string_id = agent.get("agent_id", "")
    
    total       = await db.leads.count_documents({"agent_id": agent_string_id})
    called      = await db.leads.count_documents({"agent_id": agent_string_id, "status": "done"})
    interested  = await db.leads.count_documents({"agent_id": agent_string_id, "outcome": "interested"})
    not_int     = await db.leads.count_documents({"agent_id": agent_string_id, "outcome": "not_interested"})
    callback    = await db.leads.count_documents({"agent_id": agent_string_id, "outcome": "callback"})
    no_answer   = await db.leads.count_documents({"agent_id": agent_string_id, "outcome": "no_answer"})
    return {"total": total, "called": called, "interested": interested,
            "not_interested": not_int, "callback": callback, "no_answer": no_answer}

@router.delete("/{agent_id}")
async def delete(agent_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    if db is None:
        # Development mode
        return {"deleted": True, "message": "Agent deleted in development mode"}
    
    await db.agents.delete_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
    return {"deleted": True}
