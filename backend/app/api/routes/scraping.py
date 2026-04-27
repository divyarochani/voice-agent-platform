"""
Web Scraping API Routes - JustDial and Google Maps Lead Scraping + Local Data Search
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from app.core.auth import get_current_user
from app.core.database import get_db
from app.services.web_scraper_service import web_scraper_service
from app.services.local_data_search_service import local_data_search_service
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
import logging
from datetime import datetime
from bson import ObjectId

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/scraping", tags=["scraping"])

class ScrapeRequest(BaseModel):
    search_query: str
    city: str
    max_results: int = 50
    sources: List[str] = ["justdial", "google_maps"]  # Which sources to scrape
    agent_id: Optional[str] = None  # Optional agent to assign leads to

class BulkScrapeRequest(BaseModel):
    queries: List[Dict[str, str]]  # [{"search_query": "restaurants", "city": "Mumbai"}]
    max_results_per_query: int = 30
    agent_id: Optional[str] = None

@router.post("/scrape-leads")
async def scrape_leads(
    request: ScrapeRequest,
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    """Scrape leads from JustDial and Google Maps"""
    try:
        logger.info(f"🔍 Starting lead scraping: {request.search_query} in {request.city}")
        
        # Validate agent if provided
        agent = None
        if request.agent_id:
            agent = await db.agents.find_one({
                "_id": ObjectId(request.agent_id),
                "user_id": current_user["_id"]
            })
            if not agent:
                raise HTTPException(404, "Agent not found")
        
        # Start scraping
        scrape_result = await web_scraper_service.scrape_combined(
            search_query=request.search_query,
            city=request.city,
            max_results=request.max_results
        )
        
        if not scrape_result['success']:
            raise HTTPException(500, f"Scraping failed: {scrape_result.get('error', 'Unknown error')}")
        
        # Save leads to database in background
        if scrape_result['leads']:
            background_tasks.add_task(
                save_scraped_leads,
                scrape_result['leads'],
                current_user["_id"],
                request.agent_id,
                db
            )
        
        return {
            "success": True,
            "message": f"Successfully scraped {scrape_result['total_leads']} leads",
            "search_query": request.search_query,
            "city": request.city,
            "total_leads": scrape_result['total_leads'],
            "justdial_leads": scrape_result['justdial_leads'],
            "gmaps_leads": scrape_result['gmaps_leads'],
            "leads_preview": scrape_result['leads'][:5],  # Show first 5 leads
            "agent_assigned": agent.get('campaign_name') if agent else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Lead scraping failed: {e}")
        raise HTTPException(500, f"Scraping failed: {str(e)}")

@router.post("/bulk-scrape")
async def bulk_scrape_leads(
    request: BulkScrapeRequest,
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    """Bulk scrape leads from multiple queries"""
    try:
        logger.info(f"🚀 Starting bulk scraping: {len(request.queries)} queries")
        
        # Validate agent if provided
        agent = None
        if request.agent_id:
            agent = await db.agents.find_one({
                "_id": ObjectId(request.agent_id),
                "user_id": current_user["_id"]
            })
            if not agent:
                raise HTTPException(404, "Agent not found")
        
        all_results = []
        total_leads = 0
        
        # Process each query
        for query_data in request.queries:
            try:
                search_query = query_data.get('search_query', '')
                city = query_data.get('city', '')
                
                if not search_query or not city:
                    continue
                
                logger.info(f"📍 Scraping: {search_query} in {city}")
                
                result = await web_scraper_service.scrape_combined(
                    search_query=search_query,
                    city=city,
                    max_results=request.max_results_per_query
                )
                
                if result['success']:
                    all_results.append(result)
                    total_leads += result['total_leads']
                    
                    # Save leads in background
                    if result['leads']:
                        background_tasks.add_task(
                            save_scraped_leads,
                            result['leads'],
                            current_user["_id"],
                            request.agent_id,
                            db
                        )
                
            except Exception as e:
                logger.error(f"❌ Error scraping {query_data}: {e}")
                continue
        
        return {
            "success": True,
            "message": f"Bulk scraping completed: {total_leads} total leads from {len(all_results)} successful queries",
            "total_queries": len(request.queries),
            "successful_queries": len(all_results),
            "total_leads": total_leads,
            "results": all_results,
            "agent_assigned": agent.get('campaign_name') if agent else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Bulk scraping failed: {e}")
        raise HTTPException(500, f"Bulk scraping failed: {str(e)}")

@router.get("/scraping-history")
async def get_scraping_history(
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    """Get scraping history for the user"""
    try:
        # Get leads that were scraped (have source field)
        scraped_leads = await db.leads.find({
            "user_id": current_user["_id"],
            "source": {"$exists": True}
        }).sort("created_at", -1).limit(100).to_list(None)
        
        # Group by scraping session
        sessions = {}
        for lead in scraped_leads:
            scraped_at = lead.get('scraped_at', lead.get('created_at', ''))
            session_key = f"{lead.get('source', 'unknown')}_{lead.get('search_query', 'unknown')}_{scraped_at[:10]}"
            
            if session_key not in sessions:
                sessions[session_key] = {
                    'source': lead.get('source', 'unknown'),
                    'search_query': lead.get('search_query', 'Unknown'),
                    'city': lead.get('city', 'Unknown'),
                    'scraped_at': scraped_at,
                    'leads_count': 0,
                    'sample_leads': []
                }
            
            sessions[session_key]['leads_count'] += 1
            if len(sessions[session_key]['sample_leads']) < 3:
                sessions[session_key]['sample_leads'].append({
                    'name': lead.get('name', 'Unknown'),
                    'phone': lead.get('phone', 'No phone')
                })
        
        return {
            "success": True,
            "total_sessions": len(sessions),
            "total_scraped_leads": len(scraped_leads),
            "sessions": list(sessions.values())
        }
        
    except Exception as e:
        logger.error(f"❌ Error getting scraping history: {e}")
        raise HTTPException(500, f"Failed to get scraping history: {str(e)}")

@router.post("/search-all-local")
async def search_all_local_data(
    request: dict,
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    """Search through all local datasets (restaurants, coaching centers, food stalls)"""
    try:
        query = request.get('query', '')
        max_results = request.get('max_results', 20)
        
        if not query:
            raise HTTPException(400, "Query parameter is required")
        
        logger.info(f"🔍 Searching ALL local datasets for: {query}")
        
        # Search across all datasets
        all_results = local_data_search_service.search_local_data(
            query=query,
            max_results=max_results
        )
        
        if not all_results:
            return {
                "success": False,
                "message": f"No results found in any local dataset for '{query}'",
                "query": query,
                "results": [],
                "total_found": 0,
                "datasets_searched": ["restaurants", "coaching", "food_stalls"]
            }
        
        # Convert results to lead format and save to database
        leads = []
        for result in all_results:
            lead = {
                "name": result.get('name', 'Unknown'),
                "phone": result.get('phone', ''),
                "address": result.get('address', ''),
                "city": result.get('city', 'Jaipur'),
                "source": result.get('source', f"local_{result.get('dataset', 'unknown')}"),
                "business_type": result.get('business_type', result.get('specialization', '')),
                "specialty": result.get('specialty', result.get('courses', [])),
                "website": result.get('website', ''),
                "scraped_at": datetime.utcnow().isoformat(),
                "search_query": query,
                "dataset": result.get('dataset', 'unknown')
            }
            leads.append(lead)
        
        # Save leads to database
        saved_count = 0
        try:
            for lead in leads:
                # Check for duplicates
                existing = await db.leads.find_one({
                    "user_id": current_user["_id"],
                    "phone": lead["phone"]
                })
                
                if not existing and lead["phone"]:
                    lead_doc = {
                        **lead,
                        "user_id": current_user["_id"],
                        "status": "new",
                        "created_at": datetime.utcnow()
                    }
                    await db.leads.insert_one(lead_doc)
                    saved_count += 1
            
            logger.info(f"✅ Saved {saved_count} new leads from local data search")
            
        except Exception as e:
            logger.error(f"❌ Error saving local search results: {e}")
        
        return {
            "success": True,
            "query": query,
            "results": all_results,
            "total_found": len(all_results),
            "message": f"Found {len(all_results)} results across all local datasets",
            "saved_to_leads": saved_count,
            "datasets_searched": ["restaurants", "coaching", "food_stalls"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ All local data search failed: {e}")
        raise HTTPException(500, f"Local data search failed: {str(e)}")

@router.post("/search-local")
async def search_local_data(
    request: dict,
    current_user=Depends(get_current_user),
    db=Depends(get_db)
):
    """Search through local datasets (restaurants, coaching centers, food stalls)"""
    try:
        query = request.get('query', '')
        dataset = request.get('dataset', 'restaurants')  # 'restaurants', 'coaching', 'food_stalls'
        max_results = request.get('max_results', 20)
        
        if not query:
            raise HTTPException(400, "Query parameter is required")
        
        logger.info(f"🔍 Searching local {dataset} data for: {query}")
        
        # Search in the specified dataset
        results = local_data_search_service.search_dataset(
            query=query,
            dataset=dataset,
            max_results=max_results
        )
        
        if not results:
            return {
                "success": False,
                "message": f"No results found in {dataset} dataset for '{query}'",
                "query": query,
                "dataset": dataset,
                "results": [],
                "total_found": 0
            }
        
        # Convert results to lead format and save to database in background
        leads = []
        for result in results:
            lead = {
                "name": result.get('name', 'Unknown'),
                "phone": result.get('phone', ''),
                "address": result.get('address', ''),
                "city": result.get('city', 'Jaipur'),
                "source": f"local_{dataset}",
                "business_type": result.get('business_type', result.get('specialization', '')),
                "specialty": result.get('specialty', result.get('courses', [])),
                "website": result.get('website', ''),
                "scraped_at": datetime.utcnow().isoformat(),
                "search_query": query
            }
            leads.append(lead)
        
        # Save leads to database
        try:
            saved_count = 0
            for lead in leads:
                # Check for duplicates
                existing = await db.leads.find_one({
                    "user_id": current_user["_id"],
                    "phone": lead["phone"]
                })
                
                if not existing and lead["phone"]:
                    lead_doc = {
                        **lead,
                        "user_id": current_user["_id"],
                        "status": "new",
                        "created_at": datetime.utcnow()
                    }
                    await db.leads.insert_one(lead_doc)
                    saved_count += 1
            
            logger.info(f"✅ Saved {saved_count} new leads from local {dataset} data")
            
        except Exception as e:
            logger.error(f"❌ Error saving local search results: {e}")
        
        return {
            "success": True,
            "query": query,
            "dataset": dataset,
            "results": results,
            "total_found": len(results),
            "message": f"Found {len(results)} results in {dataset} dataset",
            "saved_to_leads": saved_count if 'saved_count' in locals() else 0
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Local data search failed: {e}")
        raise HTTPException(500, f"Local data search failed: {str(e)}")

@router.post("/get-leads")
async def get_leads_endpoint(
    request: dict,
    current_user=Depends(get_current_user)
):
    """Get leads using local data search or web scraping"""
    try:
        query = request.get('query', '')
        source = request.get('source', 'local')  # 'local' or 'web'
        max_results = request.get('max_results', 20)
        
        if not query:
            raise HTTPException(400, "Query parameter is required")
        
        logger.info(f"🔍 Getting leads for: {query} using source: {source}")
        
        if source == 'local':
            # Use local data search
            leads = local_data_search_service.search_local_data(
                query=query,
                max_results=max_results
            )
            
            if not leads:
                return {
                    "success": False,
                    "message": "No leads found in local data for the given query",
                    "query": query,
                    "leads_found": 0,
                    "leads": [],
                    "source": "local_data",
                    "available_categories": local_data_search_service.get_available_categories()
                }
            
            return {
                "success": True,
                "query": query,
                "leads_found": len(leads),
                "leads": leads,
                "source": "local_data",
                "message": f"Found {len(leads)} leads from local data collections",
                "available_categories": local_data_search_service.get_available_categories()
            }
        
        else:
            # Use web scraping (original functionality)
            # Extract city from query (assume last word is city)
            parts = query.split()
            if len(parts) >= 2:
                search_query = ' '.join(parts[:-1])
                city = parts[-1]
            else:
                search_query = query
                city = "Mumbai"  # Default city
            
            # Use the web scraping method
            leads = await web_scraper_service.get_leads(query, max_results=max_results)
            
            return {
                "success": len(leads) > 0,
                "query": query,
                "search_query": search_query,
                "city": city,
                "leads_found": len(leads),
                "leads": leads,
                "source": "web_scraping",
                "message": f"Found {len(leads)} leads with real phone numbers from web"
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Get leads endpoint failed: {e}")
        raise HTTPException(500, f"Failed to get leads: {str(e)}")

@router.get("/local-categories")
async def get_local_categories(current_user=Depends(get_current_user)):
    """Get available local data categories and their counts"""
    try:
        categories = local_data_search_service.get_available_categories()
        return {
            "success": True,
            "categories": categories,
            "total_entries": sum(categories.values()),
            "message": f"Found {len(categories)} data categories with {sum(categories.values())} total entries"
        }
    except Exception as e:
        logger.error(f"❌ Error getting categories: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get categories: {str(e)}")

@router.get("/category/{category_name}")
async def get_category_data(
    category_name: str, 
    limit: int = 50,
    current_user=Depends(get_current_user)
):
    """Get all data from a specific category"""
    try:
        leads = local_data_search_service.search_by_category(category_name, limit)
        
        return {
            "success": True,
            "category": category_name,
            "leads": leads,
            "total": len(leads),
            "source": "local_data",
            "message": f"Retrieved {len(leads)} entries from {category_name} category"
        }
    except Exception as e:
        logger.error(f"❌ Error getting category data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get category data: {str(e)}")

@router.post("/test-scraping")
async def test_scraping():
    """Test scraping functionality (public endpoint for testing)"""
    try:
        result = await web_scraper_service.test_scraping()
        return result
        
    except Exception as e:
        logger.error(f"❌ Scraping test failed: {e}")
        return {
            "test_passed": False,
            "error": str(e),
            "message": "Scraping test failed"
        }

@router.post("/test-search-all-local")
async def test_search_all_local_public():
    """Test search all local data functionality (public endpoint for testing)"""
    try:
        query = "restaurant"
        
        # Debug info
        categories = local_data_search_service.get_available_categories()
        logger.info(f"Available categories: {categories}")
        
        # Search across all datasets
        all_results = local_data_search_service.search_local_data(
            query=query,
            max_results=10
        )
        
        logger.info(f"Search results for '{query}': {len(all_results)} results")
        
        return {
            "success": len(all_results) > 0,
            "query": query,
            "results": all_results,
            "total_found": len(all_results),
            "message": f"Test completed - found {len(all_results)} results across all datasets",
            "datasets_searched": ["restaurants", "coaching", "food_stalls"],
            "available_categories": categories,
            "debug_info": f"Service loaded: {bool(local_data_search_service.loaded_data)}"
        }
        
    except Exception as e:
        logger.error(f"❌ Test search all local failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "Test search all local failed"
        }

@router.get("/scraping-sources")
async def get_scraping_sources():
    """Get available scraping sources"""
    return {
        "sources": [
            {
                "id": "local",
                "name": "Local Data Collections",
                "description": "Search through curated local business data (restaurants, coaching centers, food stalls)",
                "supported_cities": ["Jaipur"],
                "data_fields": ["name", "phone", "address", "specialty", "business_type", "courses"],
                "categories": local_data_search_service.get_available_categories()
            },
            {
                "id": "web",
                "name": "Google Search + Website Extraction",
                "description": "Searches Google for businesses and extracts phone numbers from their websites",
                "supported_cities": ["All Indian cities"],
                "data_fields": ["name", "phone", "address", "website", "city"]
            },
            {
                "id": "justdial",
                "name": "JustDial (Legacy)",
                "description": "Business directory with phone numbers and addresses",
                "supported_cities": ["Mumbai", "Delhi", "Bangalore", "Chennai", "Kolkata", "Pune", "Hyderabad"],
                "data_fields": ["name", "phone", "address", "rating", "website"]
            }
        ],
        "popular_queries": {
            "local_data": [
                "restaurants",
                "food stalls", 
                "coaching centers",
                "software training",
                "programming institutes",
                "street food",
                "traditional food",
                "java training",
                "python classes"
            ],
            "web_scraping": [
                "restaurants",
                "hotels", 
                "hospitals",
                "schools",
                "coaching classes",
                "beauty parlors",
                "gyms",
                "real estate agents",
                "car dealers",
                "electronics shops",
                "medical stores",
                "grocery stores",
                "travel agents",
                "insurance agents",
                "lawyers"
            ]
        }
    }

async def save_scraped_leads(leads: List[Dict[str, Any]], user_id: str, agent_id: Optional[str], db):
    """Background task to save scraped leads to database"""
    try:
        logger.info(f"💾 Saving {len(leads)} scraped leads to database")
        
        saved_count = 0
        for lead_data in leads:
            try:
                # Prepare lead document
                lead_doc = {
                    "user_id": user_id,
                    "name": lead_data.get('name', 'Unknown Business'),
                    "phone": lead_data.get('phone', ''),
                    "address": lead_data.get('address', ''),
                    "city": lead_data.get('city', ''),
                    "source": lead_data.get('source', 'scraped'),
                    "search_query": lead_data.get('search_query', ''),
                    "rating": lead_data.get('rating'),
                    "website": lead_data.get('website'),
                    "status": "new",
                    "created_at": datetime.utcnow(),
                    "scraped_at": lead_data.get('scraped_at')
                }
                
                # Assign to agent if provided
                if agent_id:
                    lead_doc["agent_id"] = agent_id
                
                # Check for duplicates (by phone number)
                existing = await db.leads.find_one({
                    "user_id": user_id,
                    "phone": lead_doc["phone"]
                })
                
                if not existing and lead_doc["phone"]:
                    await db.leads.insert_one(lead_doc)
                    saved_count += 1
                
            except Exception as e:
                logger.error(f"❌ Error saving lead {lead_data.get('name', 'Unknown')}: {e}")
                continue
        
        logger.info(f"✅ Saved {saved_count} new leads to database")
        
    except Exception as e:
        logger.error(f"❌ Error in save_scraped_leads background task: {e}")