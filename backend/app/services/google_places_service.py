"""
Google Places API Service - Get REAL business phone numbers
"""
import os
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
import asyncio
import aiohttp

logger = logging.getLogger(__name__)

class GooglePlacesService:
    def __init__(self):
        self.api_key = os.getenv('GOOGLE_PLACES_API_KEY')
        self.base_url = 'https://maps.googleapis.com/maps/api/place'
        
    async def search_businesses(self, query: str, city: str, max_results: int = 50) -> List[Dict[str, Any]]:
        """
        Search for real businesses using Google Places API
        
        To use this service:
        1. Get Google Places API key from Google Cloud Console
        2. Enable Places API
        3. Set GOOGLE_PLACES_API_KEY environment variable
        4. Set up billing (required for production use)
        """
        
        if not self.api_key:
            logger.error("❌ Google Places API key not configured")
            logger.info("💡 To get real business data:")
            logger.info("   1. Get API key from Google Cloud Console")
            logger.info("   2. Enable Places API")
            logger.info("   3. Set GOOGLE_PLACES_API_KEY environment variable")
            logger.info("   4. Set up billing account")
            return []
        
        try:
            logger.info(f"🔍 Searching Google Places for: {query} in {city}")
            
            # Step 1: Text search to find businesses
            search_results = await self._text_search(f"{query} in {city}")
            
            if not search_results:
                logger.warning("⚠️ No businesses found in search")
                return []
            
            # Step 2: Get detailed information for each business
            businesses = []
            for place in search_results[:max_results]:
                try:
                    details = await self._get_place_details(place['place_id'])
                    if details and details.get('formatted_phone_number'):
                        business = {
                            'name': details['name'],
                            'phone': details['formatted_phone_number'],
                            'address': details.get('formatted_address', ''),
                            'rating': details.get('rating', 0),
                            'website': details.get('website', ''),
                            'city': city,
                            'search_query': query,
                            'source': 'google_places_api',
                            'scraped_at': datetime.utcnow().isoformat()
                        }
                        businesses.append(business)
                        logger.info(f"✅ Found: {business['name']} - {business['phone']}")
                    
                    # Rate limiting - Google allows 10 requests per second
                    await asyncio.sleep(0.1)
                    
                except Exception as e:
                    logger.error(f"❌ Error getting details for place: {e}")
                    continue
            
            logger.info(f"✅ Google Places search completed: {len(businesses)} real businesses found")
            return businesses
            
        except Exception as e:
            logger.error(f"❌ Google Places API error: {e}")
            return []
    
    async def _text_search(self, query: str) -> List[Dict[str, Any]]:
        """Perform text search using Google Places API"""
        try:
            url = f"{self.base_url}/textsearch/json"
            params = {
                'query': query,
                'key': self.api_key,
                'type': 'establishment'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data['status'] == 'OK':
                            return data['results']
                        else:
                            logger.error(f"❌ Google Places API error: {data['status']}")
                            return []
                    else:
                        logger.error(f"❌ HTTP error: {response.status}")
                        return []
                        
        except Exception as e:
            logger.error(f"❌ Text search error: {e}")
            return []
    
    async def _get_place_details(self, place_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information for a specific place"""
        try:
            url = f"{self.base_url}/details/json"
            params = {
                'place_id': place_id,
                'key': self.api_key,
                'fields': 'name,formatted_phone_number,formatted_address,rating,website,opening_hours'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data['status'] == 'OK':
                            return data['result']
                        else:
                            logger.error(f"❌ Place details error: {data['status']}")
                            return None
                    else:
                        logger.error(f"❌ HTTP error: {response.status}")
                        return None
                        
        except Exception as e:
            logger.error(f"❌ Place details error: {e}")
            return None

# Global instance
google_places_service = GooglePlacesService()