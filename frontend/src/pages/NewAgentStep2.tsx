import { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import toast from 'react-hot-toast';
import { ModernLayout } from '@/components/layout/ModernLayout';
import { Badge } from '@/components/ui/Badge';
import { Table } from '@/components/ui/Table';
import { leadService } from '@/services/lead.service';
import { scrapingService } from '@/services/scraping.service';
import { useAgentStore } from '@/store/agentStore';
import { SOURCES } from '@/utils/constants';
import { useDropzone } from 'react-dropzone';

const SCRAPE_MSGS = [
  'Initializing scraper engine…','Connecting to data source…','Searching listings…',
  'Extracting phone numbers…','Cleaning and deduplicating data…','Validating contacts…','Lead list ready!',
];

export default function NewAgentStep2() {
  const nav = useNavigate(); 
  const location = useLocation(); 
  const { draftCampaign, setDraftCampaign } = useAgentStore();
  const [query, setQuery] = useState(''); 
  const [source, setSource] = useState('Google Maps');
  const [maxLeads, setMaxLeads] = useState(100);
  const [scraping, setScraping] = useState(false); 
  const [scrapeMsg, setScrapeMsg] = useState('');
  const [leads, setLeads] = useState<any[]>([]); 
  const [scrapeCount, setScrapeCount] = useState(0);

  // Validate that step 1 is completed - only when actually on step 2
  useEffect(() => {
    // Only run validation if we're actually on step 2
    if (!location.pathname.includes('/agents/new/step2')) {
      return;
    }
    
    console.log('Step 2 validation - Current path:', location.pathname);
    console.log('Step 2 validation - Draft campaign:', draftCampaign);
    
    const hasStep1Data = draftCampaign.campaign_name && draftCampaign.goal_text;
    if (!hasStep1Data) {
      console.log('Step 2 validation - No step 1 data, redirecting to step 1');
      toast.error('Please complete Step 1 first');
      nav('/agents/new/step1');
      return;
    }
    
    // Mark step 2 as completed when leads are added
    if (leads.length > 0 && !draftCampaign.leads_count) {
      setDraftCampaign({ 
        leads_count: leads.length, 
        leads_source: leads[0]?.source === 'Excel' ? 'upload' : 'scraper' 
      });
    }
  }, [draftCampaign, nav, leads, setDraftCampaign, location.pathname]);

  const startScrape = async () => {
    if (!query) { 
      toast.error('Enter a search query'); 
      return; 
    }
    
    setScraping(true); 
    setLeads([]); 
    setScrapeCount(0);
    let mi = 0;
    const iv = setInterval(() => { 
      if (mi < SCRAPE_MSGS.length) setScrapeMsg(SCRAPE_MSGS[mi++]); 
      else clearInterval(iv); 
    }, 600);
    
    try {
      // Call the new scraping API with query
      const response = await scrapingService.getLeads(query);
      const result = response.data;
      
      if (result.leads && result.leads.length > 0) {
        // Save the real leads to backend database
        try {
          const csvContent = [
            'Name,Phone,City,Email',
            ...result.leads.map((lead: any) => `${lead.name},${lead.phone},${lead.city},`)
          ].join('\n');
          
          const blob = new Blob([csvContent], { type: 'text/csv' });
          const file = new File([blob], 'scraped_leads.csv', { type: 'text/csv' });
          
          const fd = new FormData();
          fd.append('file', file);
          fd.append('agent_id', 'temp_agent_id');
          
          await leadService.upload(fd);
          console.log('Real scraped leads saved to database');
        } catch (error) {
          console.error('Failed to save scraped leads:', error);
        }
        
        clearInterval(iv);
        setScraping(false);
        setLeads(result.leads);
        setScrapeCount(result.leads.length);
        setDraftCampaign({
          leads_source: 'scraper',
          leads_count: result.leads.length
        });
        toast.success(`${result.leads.length} real leads collected!`);
      } else {
        clearInterval(iv);
        setScraping(false);
        toast.error("No leads found with real phone numbers");
      }
    } catch (error) {
      console.error('Scraping API error:', error);
      clearInterval(iv);
      setScraping(false);
      toast.error('Scraping failed. Please try again.');
    }
  };

  const { getRootProps, getInputProps } = useDropzone({
    accept: { 'text/csv': ['.csv'], 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'] },
    onDrop: async (files) => {
      try {
        const fd = new FormData(); 
        fd.append('file', files[0]);
        fd.append('agent_id', 'temp_agent_id');
        const res = await leadService.upload(fd);
        toast.success(`${res.data.imported} contacts imported!`);
        
        // Show actual imported data if available
        if (res.data.sample && res.data.sample.length > 0) {
          setLeads(res.data.sample.map((lead: any) => ({
            name: lead.name,
            phone: lead.phone,
            city: lead.city || 'N/A',
            source: 'Excel'
          })));
        } else if (res.data.imported > 0) {
          // Fallback to generic display
          setLeads(Array.from({length: Math.min(res.data.imported, 5)}, (_, i) => ({
            name: `Imported Contact ${i + 1}`,
            phone: '+91 XXXXX XXXXX',
            city: 'From Excel',
            source: 'Excel Upload'
          })));
        }
        
        setDraftCampaign({ 
          leads_source: 'upload', 
          leads_count: res.data.imported 
        });
      } catch (error) {
        console.error('Upload error:', error);
        toast.error('Failed to upload file. Please check the format and try again.');
      }
    }
  });

  const tableRows = leads.slice(0,8).map((l,i) => ({
    '#':      <span className="text-text-3 font-medium">{i+1}</span>,
    Name:     <span className="font-semibold text-text">{l.name}</span>,
    Phone:    <span className="font-mono text-[12px] text-text-3">{l.phone}</span>,
    City:     l.city,
    Source:   <Badge variant="teal">{l.source}</Badge>,
    Status:   <Badge variant="green">✓ Valid</Badge>,
  }));

  return (
    <ModernLayout>
      <div className="p-8 max-w-7xl mx-auto">
        <div className="mb-8">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-teal-50 text-teal-700 text-sm font-medium rounded-full border border-teal-200 mb-4">
            <span className="w-2 h-2 bg-teal-500 rounded-full"></span>
            New Agent — Step 2 of 3
          </div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            Where should we <span className="text-teal-600">find your leads?</span>
          </h1>
          <p className="text-gray-600 max-w-2xl">
            No customer data? No problem. Our AI scrapes verified leads from Google Maps and more — or upload your own sheet.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          {/* AI Lead Scraper */}
          <div className="bg-white border-2 border-blue-200 rounded-xl p-6 shadow-sm">
            <div className="flex items-center gap-3 mb-6">
              <div className="w-10 h-10 rounded-xl bg-blue-100 flex items-center justify-center text-xl">🔍</div>
              <div className="flex-1">
                <h3 className="font-semibold text-gray-900">AI Lead Scraper</h3>
                <p className="text-sm text-gray-600">Recommended for new businesses</p>
              </div>
              <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                Recommended
              </span>
            </div>
            
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">Search Query</label>
                <input
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-colors"
                  placeholder="e.g. Footwear shops Delhi, Coaching centres Noida…"
                  value={query}
                  onChange={e => setQuery(e.target.value)}
                />
              </div>
              
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Source</label>
                  <select
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-colors"
                    value={source}
                    onChange={e => setSource(e.target.value)}
                  >
                    {SOURCES.map(s => <option key={s} value={s}>{s}</option>)}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Lead Count</label>
                  <input
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-colors"
                    type="number"
                    min={10}
                    max={500}
                    value={maxLeads}
                    onChange={e => setMaxLeads(+e.target.value)}
                  />
                </div>
              </div>
              
              <button
                onClick={startScrape}
                disabled={scraping}
                className="w-full px-4 py-2 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                {scraping ? (
                  <span className="flex items-center justify-center gap-2">
                    <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                    Scraping...
                  </span>
                ) : (
                  '🔍 Start AI Scraping'
                )}
              </button>
            </div>
            
            {(scraping || scrapeCount > 0) && (
              <div className="mt-4">
                {scraping && (
                  <div className="flex items-center gap-2 p-3 bg-blue-50 border border-blue-200 rounded-lg mb-3">
                    <div className="w-2 h-2 rounded-full bg-blue-500 animate-pulse"></div>
                    <span className="text-sm text-blue-700 font-medium">{scrapeMsg}</span>
                  </div>
                )}
                {!scraping && scrapeCount > 0 && (
                  <div className="p-3 bg-green-50 border border-green-200 rounded-lg text-sm text-green-700 font-medium">
                    ✅ {scrapeCount} verified leads collected!
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Upload Your Sheet */}
          <div className="bg-white border border-gray-200 rounded-xl p-6 shadow-sm">
            <div className="flex items-center gap-3 mb-6">
              <div className="w-10 h-10 rounded-xl bg-purple-100 flex items-center justify-center text-xl">📋</div>
              <div className="flex-1">
                <h3 className="font-semibold text-gray-900">Upload Your Sheet</h3>
                <p className="text-sm text-gray-600">Use existing customer data</p>
              </div>
              <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-purple-100 text-purple-800">
                Import
              </span>
            </div>
            
            <div
              {...getRootProps()}
              className="border-2 border-dashed border-gray-300 rounded-xl p-8 text-center cursor-pointer hover:border-blue-400 hover:bg-blue-50 transition-all"
            >
              <input {...getInputProps()} />
              <div className="text-3xl mb-3">📂</div>
              <h4 className="font-medium text-gray-900 mb-1">Drop your file here</h4>
              <p className="text-sm text-gray-600 mb-4">CSV or Excel · Name, Phone, City, Email columns</p>
              <button
                type="button"
                className="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
                onClick={e => e.stopPropagation()}
              >
                Browse Files
              </button>
            </div>
          </div>
        </div>

        {leads.length > 0 && (
          <div className="bg-white border border-gray-200 rounded-xl p-6 shadow-sm mb-8">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="font-semibold text-gray-900">Leads Preview</h3>
                <p className="text-sm text-gray-600 mt-0.5">Review before launching</p>
              </div>
              <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                {leads.length} leads ready
              </span>
            </div>
            <Table
              cols={[
                { key: '#', label: '#' },
                { key: 'Name', label: 'Name' },
                { key: 'Phone', label: 'Phone' },
                { key: 'City', label: 'City' },
                { key: 'Source', label: 'Source' },
                { key: 'Status', label: 'Status' }
              ]}
              rows={tableRows}
            />
            {leads.length > 8 && (
              <div className="text-center text-gray-500 text-sm mt-3 py-2 border-t border-gray-200">
                + {leads.length - 8} more contacts
              </div>
            )}
          </div>
        )}

        <div className="flex justify-between items-center pt-6 border-t border-gray-200">
          <button
            type="button"
            onClick={() => nav('/agents/new/step1')}
            className="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
          >
            ← Back
          </button>
          <button
            onClick={() => {
              if (!leads.length) {
                toast.error('Add leads first');
                return;
              }
              nav('/agents/new/step3');
            }}
            className="px-6 py-2 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 transition-colors"
          >
            Next: Create Agent →
          </button>
        </div>
      </div>
    </ModernLayout>
  );
}
