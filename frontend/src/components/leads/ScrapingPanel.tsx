import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { scrapingService } from '@/services/scraping.service';
import type { Agent } from '@/types/agent.types';

interface ScrapingPanelProps {
  agent: Agent;
  onLeadsScraped?: () => void;
}

export function ScrapingPanel({ agent, onLeadsScraped }: ScrapingPanelProps) {
  const [searchQuery, setSearchQuery] = useState('');
  const [maxResults, setMaxResults] = useState(50);
  const [showBulkScraping, setShowBulkScraping] = useState(false);
  const [bulkQueries, setBulkQueries] = useState([
    { search_query: '', city: '' },
    { search_query: '', city: '' },
    { search_query: '', city: '' }
  ]);

  const queryClient = useQueryClient();

  // Get scraping sources
  const { data: sourcesData } = useQuery({
    queryKey: ['scraping-sources'],
    queryFn: () => scrapingService.getSources(),
    select: (response) => response.data
  });

  // Get scraping history
  const { data: historyData, refetch: refetchHistory } = useQuery({
    queryKey: ['scraping-history'],
    queryFn: () => scrapingService.getHistory(),
    select: (response) => response.data
  });

  // Single scrape mutation
  const scrapeMutation = useMutation({
    mutationFn: scrapingService.scrapeLeads,
    onSuccess: (response: any) => {
      const data = response.data;
      toast.success(`Successfully scraped ${data.total_leads} leads!`);
      setSearchQuery('');
      setCity('');
      refetchHistory();
      onLeadsScraped?.();
      // Refresh leads data
      queryClient.invalidateQueries({ queryKey: ['leads', agent.agent_id] });
    },
    onError: (error: any) => {
      console.error('Scraping error:', error);
      if (error?.response?.status === 403) {
        toast.error('Authentication required. Please log in again.');
      } else if (error?.response?.status === 401) {
        toast.error('Session expired. Please log in again.');
      } else {
        toast.error(error?.response?.data?.message || 'Scraping failed');
      }
    }
  });

  // Bulk scrape mutation
  const bulkScrapeMutation = useMutation({
    mutationFn: scrapingService.bulkScrape,
    onSuccess: (response: any) => {
      const data = response.data;
      toast.success(`Bulk scraping completed! ${data.total_leads} leads from ${data.successful_queries} queries`);
      setBulkQueries([
        { search_query: '', city: '' },
        { search_query: '', city: '' },
        { search_query: '', city: '' }
      ]);
      refetchHistory();
      onLeadsScraped?.();
      // Refresh leads data
      queryClient.invalidateQueries({ queryKey: ['leads', agent.agent_id] });
    },
    onError: (error: any) => {
      console.error('Bulk scraping error:', error);
      if (error?.response?.status === 403) {
        toast.error('Authentication required. Please log in again.');
      } else if (error?.response?.status === 401) {
        toast.error('Session expired. Please log in again.');
      } else {
        toast.error(error?.response?.data?.message || 'Bulk scraping failed');
      }
    }
  });

  const handleSingleScrape = () => {
    // Always search local database instead of web scraping
    if (!searchQuery.trim()) {
      toast.error('Please enter a search query');
      return;
    }

    const localSearchMutation = {
      mutate: async () => {
        try {
          // Search through all local datasets
          const response = await scrapingService.searchAllLocalData({
            query: searchQuery.trim(),
            max_results: maxResults
          });
          const data = response.data;
          
          if (data.success && data.results && data.results.length > 0) {
            toast.success(`Found ${data.results.length} results from local database!`);
            setSearchQuery('');
            refetchHistory();
            onLeadsScraped?.();
            // Refresh leads data
            queryClient.invalidateQueries({ queryKey: ['leads', agent.agent_id] });
          } else {
            toast.error(`No results found in local database for "${searchQuery}"`);
          }
        } catch (error: any) {
          console.error('Local search error:', error);
          if (error?.response?.status === 403) {
            toast.error('Authentication required. Please log in again.');
          } else if (error?.response?.status === 401) {
            toast.error('Session expired. Please log in again.');
          } else {
            toast.error(error?.response?.data?.message || 'Local search failed');
          }
        }
      },
      isPending: scrapeMutation.isPending
    };

    localSearchMutation.mutate();
  };

  const handleBulkScrape = () => {
    const validQueries = bulkQueries.filter(q => 
      q.search_query.trim() && q.city.trim()
    );

    if (validQueries.length === 0) {
      toast.error('Please enter at least one valid query');
      return;
    }

    bulkScrapeMutation.mutate({
      queries: validQueries,
      max_results_per_query: Math.floor(maxResults / validQueries.length),
      agent_id: agent._id
    });
  };

  const updateBulkQuery = (index: number, field: 'search_query' | 'city', value: string) => {
    const updated = [...bulkQueries];
    updated[index][field] = value;
    setBulkQueries(updated);
  };

  const addBulkQuery = () => {
    setBulkQueries([...bulkQueries, { search_query: '', city: '' }]);
  };

  const removeBulkQuery = (index: number) => {
    if (bulkQueries.length > 1) {
      setBulkQueries(bulkQueries.filter((_, i) => i !== index));
    }
  };

  return (
    <div className="bg-gradient-to-r from-purple-50 to-pink-50 border border-purple-200 rounded-xl p-6 mb-8">
      <div className="flex items-start justify-between mb-6">
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-2">
            <span className="text-2xl">🕷️</span>
            <h3 className="font-semibold text-gray-900">Web Scraping</h3>
            <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-purple-100 text-purple-800">
              Lead Generation
            </span>
          </div>
          <p className="text-gray-600 mb-4">
            Search through your local database of restaurants, coaching centers, and food stalls in Jaipur. Results will be automatically assigned to this agent.
          </p>

          {/* Scraping Sources */}
          {sourcesData && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
              {sourcesData.sources.map((source: any) => (
                <div key={source.id} className="bg-white border border-gray-200 rounded-lg p-3">
                  <div className="font-medium text-gray-900">{source.name}</div>
                  <div className="text-sm text-gray-600 mt-1">{source.description}</div>
                  <div className="text-xs text-gray-500 mt-2">
                    Fields: {source.data_fields.join(', ')}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Scraping Mode Toggle */}
      <div className="flex gap-2 mb-6">
        <Button
          onClick={() => setShowBulkScraping(false)}
          variant={!showBulkScraping ? "primary" : "ghost"}
          size="sm"
        >
          Single Query
        </Button>
        <Button
          onClick={() => setShowBulkScraping(true)}
          variant={showBulkScraping ? "primary" : "ghost"}
          size="sm"
        >
          Bulk Search
        </Button>
      </div>

      {!showBulkScraping ? (
        /* Single Search Form */
        <div className="bg-white border border-gray-200 rounded-lg p-4 mb-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Search Query
              </label>
              <Input
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="e.g., restaurants, Java training, kachori, LMB"
                className="w-full"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Max Results
              </label>
              <Input
                type="number"
                value={maxResults}
                onChange={(e) => setMaxResults(parseInt(e.target.value) || 50)}
                min="10"
                max="100"
                className="w-full"
              />
            </div>
          </div>

          <div className="flex gap-2">
            <Button
              onClick={handleSingleScrape}
              disabled={scrapeMutation.isPending}
              className="bg-blue-600 hover:bg-blue-700 text-white"
            >
              {scrapeMutation.isPending ? (
                <span className="flex items-center gap-2">
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                  Searching Database...
                </span>
              ) : (
                <span className="flex items-center gap-2">
                  🔍 Search Local Database
                </span>
              )}
            </Button>

            {/* Quick Search Suggestions */}
            <div className="flex flex-wrap gap-2 ml-4">
              <span className="text-sm text-gray-600 self-center">Quick:</span>
              {['restaurants', 'Java training', 'kachori', 'coaching', 'food stalls'].map((query: string) => (
                <Button
                  key={query}
                  onClick={() => setSearchQuery(query)}
                  variant="ghost"
                  size="sm"
                  className="text-xs border border-blue-200 text-blue-600 hover:bg-blue-50"
                >
                  {query}
                </Button>
              ))}
            </div>
          </div>
        </div>
      ) : (
        /* Bulk Scraping Form */
        <div className="bg-white border border-gray-200 rounded-lg p-4 mb-4">
          <div className="flex items-center justify-between mb-4">
            <h4 className="font-medium text-gray-900">Bulk Scraping Queries</h4>
            <Button
              onClick={addBulkQuery}
              variant="ghost"
              size="sm"
              className="text-purple-600 hover:bg-purple-50"
            >
              + Add Query
            </Button>
          </div>

          <div className="space-y-3 mb-4">
            {bulkQueries.map((query, index) => (
              <div key={index} className="flex gap-2 items-center">
                <div className="flex-1 grid grid-cols-2 gap-2">
                  <Input
                    value={query.search_query}
                    onChange={(e) => updateBulkQuery(index, 'search_query', e.target.value)}
                    placeholder="Search query"
                    className="w-full"
                  />
                  <Input
                    value={query.city}
                    onChange={(e) => updateBulkQuery(index, 'city', e.target.value)}
                    placeholder="City"
                    className="w-full"
                  />
                </div>
                {bulkQueries.length > 1 && (
                  <Button
                    onClick={() => removeBulkQuery(index)}
                    variant="ghost"
                    size="sm"
                    className="text-red-600 hover:bg-red-50"
                  >
                    ×
                  </Button>
                )}
              </div>
            ))}
          </div>

          <div className="flex items-center gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Max Results (total)
              </label>
              <Input
                type="number"
                value={maxResults}
                onChange={(e) => setMaxResults(parseInt(e.target.value) || 100)}
                min="20"
                max="500"
                className="w-24"
              />
            </div>

            <Button
              onClick={handleBulkScrape}
              disabled={bulkScrapeMutation.isPending}
              className="bg-purple-600 hover:bg-purple-700 text-white mt-6"
            >
              {bulkScrapeMutation.isPending ? (
                <span className="flex items-center gap-2">
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                  Bulk Scraping...
                </span>
              ) : (
                <span className="flex items-center gap-2">
                  🚀 Start Bulk Scraping
                  <span className="bg-white text-purple-600 px-2 py-0.5 rounded-full text-xs font-bold">
                    {bulkQueries.filter(q => q.search_query.trim() && q.city.trim()).length} queries
                  </span>
                </span>
              )}
            </Button>
          </div>
        </div>
      )}

      {/* Scraping History */}
      {historyData && historyData.sessions && historyData.sessions.length > 0 && (
        <div className="bg-white border border-gray-200 rounded-lg p-4">
          <div className="flex items-center justify-between mb-3">
            <h4 className="font-medium text-gray-900">Recent Scraping History</h4>
            <span className="text-sm text-gray-600">
              {historyData.total_scraped_leads} total leads scraped
            </span>
          </div>
          
          <div className="space-y-2">
            {historyData.sessions.slice(0, 5).map((session: any, index: number) => (
              <div key={index} className="flex items-center justify-between p-2 bg-gray-50 rounded">
                <div className="flex items-center gap-3">
                  <span className="text-sm font-medium text-gray-900">
                    {session.search_query}
                  </span>
                  <span className="text-sm text-gray-600">in {session.city}</span>
                  <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-purple-100 text-purple-800">
                    {session.source}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-medium text-green-600">
                    {session.leads_count} leads
                  </span>
                  <span className="text-xs text-gray-500">
                    {new Date(session.scraped_at).toLocaleDateString()}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}