import api from './api';

export interface ScrapeRequest {
  search_query: string;
  city: string;
  max_results?: number;
  sources?: string[];
  agent_id?: string;
}

export interface LocalSearchRequest {
  query: string;
  dataset: 'restaurants' | 'coaching' | 'food_stalls';
  max_results?: number;
}

export interface BulkScrapeRequest {
  queries: Array<{
    search_query: string;
    city: string;
  }>;
  max_results_per_query?: number;
  agent_id?: string;
}

export interface ScrapingSource {
  id: string;
  name: string;
  description: string;
  supported_cities: string[];
  data_fields: string[];
  categories?: Record<string, number>;
}

export interface Lead {
  name: string;
  phone: string;
  address: string;
  city: string;
  source: string;
  business_type?: string;
  specialty?: string;
  courses?: string[];
  website?: string;
  scraped_at: string;
}

export interface ScrapingSession {
  source: string;
  search_query: string;
  city: string;
  scraped_at: string;
  leads_count: number;
  sample_leads: Array<{
    name: string;
    phone: string;
  }>;
}

export const scrapingService = {
  // Search all local datasets at once
  searchAllLocalData: (request: { query: string; max_results?: number }) =>
    api.post('/api/scraping/search-all-local', {
      query: request.query,
      max_results: request.max_results || 20
    }),

  // Search local datasets
  searchLocalData: (request: LocalSearchRequest) =>
    api.post('/api/scraping/search-local', {
      query: request.query,
      dataset: request.dataset,
      max_results: request.max_results || 20
    }),

  // Get leads using local data search or web scraping
  getLeads: (query: string) =>
    api.post('/api/scraping/get-leads', {
      query: query,
      max_results: 50
    }),

  // Get local data categories
  getLocalCategories: () =>
    api.get('/api/scraping/local-categories'),

  // Get data from specific category
  getCategoryData: (categoryName: string, limit: number = 50) =>
    api.get(`/api/scraping/category/${categoryName}?limit=${limit}`),

  // Scrape leads from JustDial and Google Maps (legacy)
  scrapeLeads: (request: ScrapeRequest) =>
    api.post('/api/scraping/scrape-leads', request),

  // Bulk scrape from multiple queries (legacy)
  bulkScrape: (request: BulkScrapeRequest) =>
    api.post('/api/scraping/bulk-scrape', request),

  // Get scraping history
  getHistory: () =>
    api.get('/api/scraping/scraping-history'),

  // Test scraping functionality
  testScraping: () =>
    api.post('/api/scraping/test-scraping'),

  // Get available scraping sources
  getSources: () =>
    api.get('/api/scraping/scraping-sources'),
};