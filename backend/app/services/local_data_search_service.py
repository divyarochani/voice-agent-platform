"""
Local Data Search Service - Search through local JSON datasets
"""
import json
import os
import re
from typing import List, Dict, Any, Optional
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

class LocalDataSearchService:
    def __init__(self):
        self.data_dir = Path(__file__).parent.parent.parent  # backend directory
        self.datasets = {
            'restaurants': 'jaipur_restaurants_real_data.json',
            'coaching': 'software_coaching_centers_comprehensive_20260408.json',
            'food_stalls': 'jaipur_food_stalls_small_business_20260408.json'
        }
        self.loaded_data = {}
        self._load_datasets()
    
    def _load_datasets(self):
        """Load all JSON datasets into memory"""
        for dataset_name, filename in self.datasets.items():
            try:
                file_path = self.data_dir / filename
                if file_path.exists():
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        self.loaded_data[dataset_name] = data
                        logger.info(f"✅ Loaded {dataset_name} dataset: {len(data.get('restaurants', data.get('coaching_centers', data.get('food_businesses', []))))} entries")
                else:
                    logger.warning(f"⚠️ Dataset file not found: {filename}")
                    self.loaded_data[dataset_name] = {}
            except Exception as e:
                logger.error(f"❌ Error loading {dataset_name} dataset: {e}")
                self.loaded_data[dataset_name] = {}
    
    def get_available_categories(self) -> Dict[str, int]:
        """Get available categories and their counts"""
        categories = {}
        
        for dataset_name, data in self.loaded_data.items():
            if not data:
                categories[dataset_name] = 0
                continue
                
            if dataset_name == 'restaurants':
                count = len(data.get('restaurants', []))
            elif dataset_name == 'coaching':
                count = len(data.get('coaching_centers', []))
            elif dataset_name == 'food_stalls':
                count = len(data.get('food_businesses', []))
            else:
                count = 0
            
            categories[dataset_name] = count
        
        return categories
    
    def search_dataset(self, query: str, dataset: str, max_results: int = 20) -> List[Dict[str, Any]]:
        """Search within a specific dataset"""
        if dataset not in self.loaded_data or not self.loaded_data[dataset]:
            logger.warning(f"Dataset {dataset} not available")
            return []
        
        data = self.loaded_data[dataset]
        
        # Get the appropriate data array
        if dataset == 'restaurants':
            items = data.get('restaurants', [])
        elif dataset == 'coaching':
            items = data.get('coaching_centers', [])
        elif dataset == 'food_stalls':
            items = data.get('food_businesses', [])
        else:
            return []
        
        # Search through items
        results = []
        query_lower = query.lower()
        
        for item in items:
            if self._matches_query(item, query_lower, dataset):
                results.append(item)
                if len(results) >= max_results:
                    break
        
        logger.info(f"🔍 Found {len(results)} results for '{query}' in {dataset} dataset")
        return results
    
    def _matches_query(self, item: Dict[str, Any], query_lower: str, dataset: str) -> bool:
        """Check if an item matches the search query"""
        # Search in name
        name = item.get('name', '').lower()
        if query_lower in name:
            return True
        
        # Search in specialty/specialization
        specialty = item.get('specialty', item.get('specialization', '')).lower()
        if query_lower in specialty:
            return True
        
        # Search in address
        address = item.get('address', '').lower()
        if query_lower in address:
            return True
        
        # Dataset-specific searches
        if dataset == 'restaurants':
            # Search in cuisine
            cuisine = item.get('cuisine', '').lower()
            if query_lower in cuisine:
                return True
        
        elif dataset == 'coaching':
            # Search in courses
            courses = item.get('courses', [])
            if isinstance(courses, list):
                for course in courses:
                    if query_lower in course.lower():
                        return True
        
        elif dataset == 'food_stalls':
            # Search in business_type
            business_type = item.get('business_type', '').lower()
            if query_lower in business_type:
                return True
        
        return False
    
    def search_local_data(self, query: str, max_results: int = 20) -> List[Dict[str, Any]]:
        """Search across all local datasets"""
        all_results = []
        
        for dataset_name in self.datasets.keys():
            results = self.search_dataset(query, dataset_name, max_results // 3)
            
            # Add dataset info to results
            for result in results:
                result['dataset'] = dataset_name
                result['source'] = f'local_{dataset_name}'
            
            all_results.extend(results)
        
        # Sort by relevance (name matches first)
        query_lower = query.lower()
        all_results.sort(key=lambda x: (
            0 if query_lower in x.get('name', '').lower() else 1,
            x.get('name', '')
        ))
        
        return all_results[:max_results]
    
    def search_by_category(self, category: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get all data from a specific category"""
        if category not in self.loaded_data or not self.loaded_data[category]:
            return []
        
        data = self.loaded_data[category]
        
        # Get the appropriate data array
        if category == 'restaurants':
            items = data.get('restaurants', [])
        elif category == 'coaching':
            items = data.get('coaching_centers', [])
        elif category == 'food_stalls':
            items = data.get('food_businesses', [])
        else:
            return []
        
        # Add source info
        for item in items:
            item['dataset'] = category
            item['source'] = f'local_{category}'
        
        return items[:limit]

# Global instance
local_data_search_service = LocalDataSearchService()