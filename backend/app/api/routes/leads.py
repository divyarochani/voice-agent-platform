from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from app.core.auth import get_current_user
from app.core.database import get_db
from app.models.lead import LeadScrapeRequest
from app.tasks.scrape_tasks import run_scrape
from bson import ObjectId
from datetime import datetime
import pandas as pd
import io

router = APIRouter(prefix="/api/leads", tags=["leads"])

@router.post("/scrape")
async def scrape(data: LeadScrapeRequest, current_user=Depends(get_current_user)):
    # Development mode - return mock response
    if not hasattr(run_scrape, 'delay'):
        return {
            "task_id": "dev_task_123", 
            "status": "completed",
            "message": "Development mode - scraping not available"
        }
    
    task = run_scrape.delay(data.query, data.source, data.max_count, data.agent_id, current_user["_id"])
    return {"task_id": task.id, "status": "queued"}

@router.get("/scrape/{task_id}")
async def poll_scrape(task_id: str):
    # Development mode - return mock response
    if task_id == "dev_task_123":
        return {
            "task_id": task_id, 
            "status": "SUCCESS", 
            "result": {"scraped": 0, "message": "Development mode - no leads scraped"}
        }
    
    try:
        from app.tasks.scrape_tasks import run_scrape
        result = run_scrape.AsyncResult(task_id)
        return {"task_id": task_id, "status": result.status, "result": result.result if result.ready() else None}
    except Exception:
        return {"task_id": task_id, "status": "FAILURE", "result": {"error": "Task system not available"}}

@router.post("/upload")
async def upload(file: UploadFile = File(...), agent_id: str = "",
                 current_user=Depends(get_current_user), db=Depends(get_db)):
    
    # Development mode - handle None database
    if db is None:
        return {
            "imported": 0,
            "message": "Development mode - file upload processed but not saved to database"
        }
    
    # If no agent_id provided, create a temporary one or handle gracefully
    if not agent_id or agent_id == "temp_agent_id":
        # For now, we'll store leads without agent association
        # In a real flow, the agent would be created first
        agent_id = None
    else:
        # Validate agent_id if provided
        if len(agent_id) != 24:
            raise HTTPException(400, "Invalid agent_id format")
        
        # Verify agent exists and belongs to user
        try:
            agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
            if not agent:
                raise HTTPException(404, "Agent not found or doesn't belong to you")
        except Exception as e:
            raise HTTPException(400, f"Invalid agent_id: {str(e)}")
    
    content = await file.read()
    try:
        if file.filename.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(content))
        else:
            df = pd.read_excel(io.BytesIO(content))
    except Exception as e:
        raise HTTPException(400, f"Could not parse file. Use CSV or Excel. Error: {str(e)}")

    # Normalize column names and improve detection
    df.columns = [str(c).lower().strip().replace(' ', '_') for c in df.columns]
    
    print(f"DEBUG - Original columns: {list(df.columns)}")
    
    # Enhanced column mapping
    col_map = {}
    for c in df.columns:
        # Name column detection
        if any(k in c for k in ["name", "naam", "customer", "client", "contact", "person", "full_name", "first_name"]):
            col_map[c] = "name"
        # Phone column detection  
        elif any(k in c for k in ["phone", "mobile", "number", "mob", "contact_number", "telephone", "cell", "whatsapp"]):
            col_map[c] = "phone"
        # City column detection
        elif any(k in c for k in ["city", "location", "shahar", "address", "place", "area"]):
            col_map[c] = "city"
        # Email column detection
        elif any(k in c for k in ["email", "mail", "e_mail", "email_address", "email_id", "gmail", "yahoo", "outlook"]):
            col_map[c] = "email"
    
    print(f"DEBUG - Column mapping: {col_map}")
    
    df = df.rename(columns=col_map)
    
    print(f"DEBUG - Mapped columns: {list(df.columns)}")
    print(f"DEBUG - First few rows:")
    print(df.head().to_dict('records'))
    
    if "name" not in df.columns or "phone" not in df.columns:
        available_cols = list(df.columns)
        raise HTTPException(400, f"Sheet must have Name and Phone columns. Available columns: {available_cols}")

    leads = []
    duplicates_skipped = 0
    
    for idx, row in df.iterrows():
        name = str(row.get("name", "")).strip()
        phone = str(row.get("phone", "")).strip().replace(" ", "").replace("-", "")
        email = str(row.get("email", "")).strip().lower()
        
        # Skip empty rows
        if not name or not phone or name.lower() in ['nan', 'none', ''] or phone.lower() in ['nan', 'none', '']:
            continue
            
        if len(phone) < 7: 
            continue
        
        # Clean email field
        if email.lower() in ['nan', 'none', '', 'null']:
            email = ""
        elif email and "@" not in email:
            email = ""  # Invalid email format
            
        # Format phone number
        if not phone.startswith("+"):
            if phone.startswith("91") and len(phone) == 12:
                phone = "+" + phone
            elif len(phone) == 10:
                phone = "+91" + phone
            else:
                phone = "+91" + phone[-10:]
        
        # Check for duplicate phone number in database
        existing_lead = await db.leads.find_one({"phone": phone, "user_id": current_user["_id"]})
        if existing_lead:
            print(f"DEBUG - Skipping duplicate phone: {phone}")
            duplicates_skipped += 1
            continue
                
        leads.append({
            "agent_id":   agent_id,
            "user_id":    current_user["_id"],
            "name":       name,
            "phone":      phone,
            "city":       str(row.get("city", "")).strip(),
            "email":      email,
            "source":     "csv_upload",
            "status":     "queued",
            "created_at": datetime.utcnow(),
        })
    
    print(f"DEBUG - Processed {len(leads)} new leads, skipped {duplicates_skipped} duplicates")
    
    if leads:
        await db.leads.insert_many(leads)
        # Only update agent if agent_id is valid
        if agent_id and len(agent_id) == 24:
            await db.agents.update_one({"_id": ObjectId(agent_id)}, {"$set": {"total_leads": len(leads)}})
    
    # Return sample of imported data for verification (clean for JSON serialization)
    sample_leads = []
    for lead in leads[:3]:
        clean_lead = {
            "name": lead["name"],
            "phone": lead["phone"], 
            "city": lead["city"],
            "email": lead["email"],
            "source": lead["source"]
        }
        sample_leads.append(clean_lead)
    
    return {
        "imported": len(leads),
        "duplicates_skipped": duplicates_skipped,
        "sample": sample_leads
    }

@router.get("/{agent_id}")
async def get_leads(agent_id: str, current_user=Depends(get_current_user), db=Depends(get_db),
                    page: int = 1, limit: int = 20):
    # Development mode - return mock data
    if db is None:
        mock_leads = [
            {
                "_id": "dev_lead_1",
                "agent_id": agent_id,
                "user_id": current_user["_id"],
                "name": "John Doe",
                "phone": "+919876543210",
                "city": "Mumbai",
                "email": "john.doe@example.com",
                "source": "development",
                "status": "queued",
                "created_at": datetime.utcnow()
            },
            {
                "_id": "dev_lead_2", 
                "agent_id": agent_id,
                "user_id": current_user["_id"],
                "name": "Jane Smith",
                "phone": "+919876543211",
                "city": "Delhi",
                "email": "jane.smith@example.com",
                "source": "development",
                "status": "done",
                "created_at": datetime.utcnow()
            }
        ]
        return {"leads": mock_leads, "total": 2, "page": 1, "pages": 1}
    
    skip = (page-1)*limit
    leads = await db.leads.find({"agent_id": agent_id, "user_id": current_user["_id"]})\
                          .skip(skip).limit(limit).to_list(length=limit)
    for l in leads:
        l["_id"] = str(l["_id"])
    total = await db.leads.count_documents({"agent_id": agent_id})
    return {"leads": leads, "total": total, "page": page, "pages": (total+limit-1)//limit}
@router.post("/call-again/{agent_id}")
async def call_again(agent_id: str, current_user=Depends(get_current_user), db=Depends(get_db)):
    """Reset all leads for an agent and start calling them again."""
    
    if db is None:
        return {
            "reset": 0,
            "queued": 0,
            "message": "Development mode - no database to reset leads"
        }
    
    try:
        # Verify agent belongs to user
        agent = await db.agents.find_one({"_id": ObjectId(agent_id), "user_id": current_user["_id"]})
        if not agent:
            raise HTTPException(404, "Agent not found")
        
        agent_string_id = agent.get("agent_id", "")
        
        # Reset all leads for this agent to allow calling again
        result = await db.leads.update_many(
            {
                "agent_id": agent_string_id,
                "user_id": current_user["_id"]
            },
            {
                "$set": {
                    "status": "queued",
                    "updated_at": datetime.utcnow()
                },
                "$unset": {
                    "outcome": "",
                    "called_at": "",
                    "call_duration": "",
                    "twilio_call_sid": "",
                    "last_called": ""
                }
            }
        )
        
        # Also reset WhatsApp status to allow fresh campaigns
        await db.leads.update_many(
            {
                "agent_id": agent_string_id,
                "user_id": current_user["_id"]
            },
            {
                "$unset": {
                    "whatsapp_template_sent": "",
                    "whatsapp_template_sid": "",
                    "whatsapp_template_status": "",
                    "whatsapp_template_sent_at": "",
                    "whatsapp_sent": "",
                    "whatsapp_message_sid": "",
                    "whatsapp_status": "",
                    "whatsapp_sent_at": "",
                    "whatsapp_failed": "",
                    "whatsapp_error": "",
                    "whatsapp_opted_in": "",
                    "whatsapp_opted_out": "",
                    "whatsapp_conversation_window": "",
                    "whatsapp_last_reply": "",
                    "whatsapp_requested_callback": "",
                    "voice_callback_triggered": ""
                }
            }
        )
        
        # Now trigger calls for the reset leads
        queued_count = 0
        if result.modified_count > 0:
            try:
                # Import launch_agent function
                from app.services.agent_factory import launch_agent
                
                # Launch the agent to start calling
                launch_result = await launch_agent(agent_string_id, current_user["_id"], db)
                queued_count = launch_result.get("queued", 0)
                
                print(f"DEBUG - Call Again: Reset {result.modified_count} leads, queued {queued_count} calls")
                
            except Exception as launch_error:
                print(f"DEBUG - Error launching calls after reset: {str(launch_error)}")
                # Don't fail the entire operation if launching fails
                # The leads are still reset and can be called manually
        
        return {
            "reset": result.modified_count,
            "queued": queued_count,
            "message": f"Reset {result.modified_count} leads and started calling {queued_count} leads again!",
            "agent_id": agent_string_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Failed to reset leads and start calling again: {str(e)}")

@router.post("/fix-calling-status")
async def fix_calling_status(current_user=Depends(get_current_user), db=Depends(get_db)):
    """Fix leads stuck in calling status."""
    if db is None:
        return {"fixed": 0, "message": "Development mode - no database to fix"}
    
    try:
        from datetime import datetime, timedelta
        
        # Find ALL leads stuck in calling status (manual fix)
        # This is a manual action, so we fix all calling leads regardless of time
        result = await db.leads.update_many(
            {
                "user_id": current_user["_id"],
                "status": "calling"
            },
            {
                "$set": {
                    "status": "done",
                    "outcome": "no_answer",
                    "called_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        print(f"DEBUG - Fixed {result.modified_count} leads stuck in calling status")
        
        return {
            "fixed": result.modified_count,
            "message": f"Fixed {result.modified_count} leads stuck in calling status"
        }
        
    except Exception as e:
        print(f"DEBUG - Fix calling status error: {str(e)}")
        raise HTTPException(500, f"Failed to fix calling status: {str(e)}")