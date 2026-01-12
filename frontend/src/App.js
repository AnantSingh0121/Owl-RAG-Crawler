import { useState, useEffect } from "react";
import './App';
import axios from "axios";
import { Globe, Search, Activity, Database, AlertCircle, CheckCircle, Clock, XCircle, Play, Square } from "lucide-react";
import { Toaster, toast } from 'sonner';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [url, setUrl] = useState("");
  const [scope, setScope] = useState("page");
  const [maxDepth, setMaxDepth] = useState(2);
  const [politeness, setPoliteness] = useState("medium");
  const [jobs, setJobs] = useState([]);
  const [activeJob, setActiveJob] = useState(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState([]);
  const [isSearching, setIsSearching] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchJobs();
  }, []);
  useEffect(() => {
    if (!activeJob) return;

    const interval = setInterval(() => {
      fetchJobStatus(activeJob.job_id);
    }, 2000); 

    return () => clearInterval(interval);
  }, [activeJob]);


  const fetchJobs = async () => {
    try {
      const response = await axios.get(`${API}/crawl/jobs`);
      setJobs(response.data);
    } catch (error) {
      console.error("Error fetching jobs:", error);
    }
  };

  const fetchJobStatus = async (jobId) => {
    try {
      const response = await axios.get(`${API}/crawl/status/${jobId}`);
      setActiveJob(response.data);
    } catch (error) {
      console.error("Error fetching job status:", error);
    }
  };
  const handleRefreshJobs = () => {
    fetchJobs();
    toast.success("Jobs list refreshed!");
  };


  const startCrawl = async () => {
    if (!url) {
      toast.error("Please enter a URL");
      return;
    }

    setLoading(true);
    try {
      const response = await axios.post(`${API}/crawl/start`, {
        url,
        scope,
        max_depth: maxDepth,
        politeness,
      });
      setActiveJob(response.data);
      toast.success("Crawl started successfully!");
      setUrl("");
    } catch (error) {
      toast.error("Failed to start crawl");
      console.error("Error starting crawl:", error);
    } finally {
      setLoading(false);
    }
  };

  const stopCrawl = async (jobId) => {
    try {
      await axios.post(`${API}/crawl/stop/${jobId}`);
      toast.success("Crawl stopped");
      setActiveJob(null);
    } catch (error) {
      toast.error("Failed to stop crawl");
      console.error("Error stopping crawl:", error);
    }
  };

  const handleSearch = async () => {
    if (!searchQuery.trim()) {
      toast.error("Please enter a search query");
      return;
    }

    setIsSearching(true);
    try {
      const response = await axios.post(`${API}/search`, {
        query: searchQuery,
        top_k: 5,
      });
      setSearchResults(response.data);
      if (response.data.length === 0) {
        toast.info("No results found");
      }
    } catch (error) {
      toast.error("Search failed");
      console.error("Error searching:", error);
    } finally {
      setIsSearching(false);
    }
  };

  const getStatusColor = (status) => {
    const colors = {
      queued: "bg-gray-100 text-gray-700",
      running: "bg-blue-100 text-blue-700",
      completed: "bg-green-100 text-green-700",
      failed: "bg-red-100 text-red-700",
      stopped: "bg-orange-100 text-orange-700",
    };
    return colors[status] || "bg-gray-100 text-gray-700";
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case "running":
        return <Activity className="w-4 h-4" />;
      case "completed":
        return <CheckCircle className="w-4 h-4" />;
      case "failed":
        return <XCircle className="w-4 h-4" />;
      case "queued":
        return <Clock className="w-4 h-4" />;
      default:
        return <AlertCircle className="w-4 h-4" />;
    }
  };

  return (
    <div className="App">
      <Toaster position="top-right" richColors />
      
      {/* Header */}
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-blue-500 flex items-center justify-center">
              <Globe className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-semibold text-gray-900">Owl</h1>
              <p className="text-sm text-gray-500">RAG Web Crawler</p>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8">
        {/* Crawl Form */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-8">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Start New Crawl</h2>
          
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Website URL
              </label>
              <input
                data-testid="url-input"
                type="text"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://example.com"
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Scope
                </label>
                <select
                  data-testid="scope-select"
                  value={scope}
                  onChange={(e) => setScope(e.target.value)}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                >
                  <option value="page">Single Page</option>
                  <option value="subpath">Subpath</option>
                  <option value="domain">Entire Domain</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Max Depth
                </label>
                <input
                  data-testid="max-depth-input"
                  type="number"
                  min="1"
                  max="5"
                  value={maxDepth}
                  onChange={(e) => setMaxDepth(parseInt(e.target.value))}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Politeness
                </label>
                <select
                  data-testid="politeness-select"
                  value={politeness}
                  onChange={(e) => setPoliteness(e.target.value)}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                </select>
              </div>
            </div>

            <button
              data-testid="start-crawl-button"
              onClick={startCrawl}
              disabled={loading}
              className="w-full bg-blue-500 hover:bg-blue-600 text-white font-medium py-2.5 px-4 rounded-lg transition-all flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <Play className="w-4 h-4" />
              {loading ? "Starting..." : "Start Crawl"}
            </button>
          </div>
        </div>

        {/* Active Job Monitor */}
        {activeJob && (activeJob.status === "running" || activeJob.status === "queued") && (
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-8" data-testid="active-job-monitor">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">Active Crawl</h2>
              <button
                data-testid="stop-crawl-button"
                onClick={() => stopCrawl(activeJob.job_id)}
                className="flex items-center gap-2 px-4 py-2 bg-red-50 hover:bg-red-100 text-red-600 rounded-lg transition-all"
              >
                <Square className="w-4 h-4" />
                Stop
              </button>
            </div>

            <div className="mb-4">
              <p className="text-sm text-gray-600 mb-1">URL</p>
              <p className="text-sm font-medium text-gray-900 break-all">{activeJob.start_url}</p>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
              <div className="stat-card bg-blue-50 rounded-lg p-4">
                <p className="text-sm text-gray-600 mb-1">Crawled</p>
                <p className="text-2xl font-semibold text-blue-600" data-testid="pages-crawled">{activeJob.pages_crawled}</p>
              </div>
              <div className="stat-card bg-purple-50 rounded-lg p-4">
                <p className="text-sm text-gray-600 mb-1">Queued</p>
                <p className="text-2xl font-semibold text-purple-600" data-testid="pages-queued">{activeJob.pages_queued}</p>
              </div>
              <div className="stat-card bg-yellow-50 rounded-lg p-4">
                <p className="text-sm text-gray-600 mb-1">Skipped</p>
                <p className="text-2xl font-semibold text-yellow-600" data-testid="pages-skipped">{activeJob.pages_skipped}</p>
              </div>
              <div className="stat-card bg-red-50 rounded-lg p-4">
                <p className="text-sm text-gray-600 mb-1">Errors</p>
                <p className="text-2xl font-semibold text-red-600" data-testid="errors-count">{activeJob.errors}</p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <div className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-sm font-medium status-badge ${getStatusColor(activeJob.status)}`}>
                {getStatusIcon(activeJob.status)}
                {activeJob.status}
              </div>
            </div>
          </div>
        )}

        {/* Search Section */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 mb-8">
          <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Search className="w-5 h-5" />
            Search Crawled Content
          </h2>
          
          <div className="flex gap-3">
            <input
              data-testid="search-input"
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyPress={(e) => e.key === "Enter" && handleSearch()}
              placeholder="Enter your search query..."
              className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
            <button
              data-testid="search-button"
              onClick={handleSearch}
              disabled={isSearching}
              className="bg-blue-500 hover:bg-blue-600 text-white font-medium py-2 px-6 rounded-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isSearching ? "Searching..." : "Search"}
            </button>
          </div>

          {searchResults.length > 0 && (
            <div className="mt-6 space-y-4" data-testid="search-results">
              {searchResults.map((result, idx) => (
                <div key={idx} className="search-result border border-gray-200 rounded-lg p-4">
                  <div className="flex items-start justify-between mb-2">
                    <a
                      href={result.page_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-blue-600 hover:text-blue-700 font-medium text-sm break-all"
                      data-testid={`search-result-link-${idx}`}
                    >
                      {result.page_title || result.page_url}
                    </a>
                    <span className="text-xs text-gray-500 ml-2 whitespace-nowrap">
                      {(result.similarity_score * 100).toFixed(1)}%
                    </span>
                  </div>
                  <p className="text-sm text-gray-700 line-clamp-3">{result.chunk_text}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Recent Jobs */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Database className="w-5 h-5" />
            Recent Crawl Jobs
          </h2>
          
          {jobs.length === 0 ? (
            <p className="text-gray-500 text-center py-8" data-testid="no-jobs-message">No crawl jobs yet. Start your first crawl above!</p>
          ) : (
            <div className="space-y-3" data-testid="jobs-list">
              {jobs.slice(0, 10).map((job) => (
                <div key={job.job_id} className="crawl-card border border-gray-200 rounded-lg p-4" data-testid={`job-card-${job.job_id}`}>
                  <div className="flex items-center justify-between mb-2">
                    <p className="text-sm font-medium text-gray-900 break-all flex-1">{job.start_url}</p>
                    <div className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium status-badge ml-3 ${getStatusColor(job.status)}`}>
                      {getStatusIcon(job.status)}
                      {job.status}
                    </div>
                  </div>
                  <div className="flex items-center gap-4 text-xs text-gray-600">
                    <span>Pages: {job.pages_crawled}</span>
                    <span>Scope: {job.scope}</span>
                    <span>Depth: {job.max_depth}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;