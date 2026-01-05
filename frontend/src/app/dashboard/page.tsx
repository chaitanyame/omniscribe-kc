'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { useAuthStore, usePreferencesStore } from '@/lib/store';
import { recordingsApi, templatesApi } from '@/lib/api';
import {
  FolderOpen, School, Group, Mic, Tag, Star,
  Search, Plus, MoreVertical, Calendar, Clock, Settings
} from 'lucide-react';

export default function DashboardPage() {
  const router = useRouter();
  const clearAuth = useAuthStore((state) => state.clearAuth);
  const { preferences } = usePreferencesStore();
  
  const [recordings, setRecordings] = useState<any[]>([]);
  const [templates, setTemplates] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedTemplate, setSelectedTemplate] = useState<string | null>(null);
  const [selectedStatus, setSelectedStatus] = useState<string | null>(null);
  const [showPinnedOnly, setShowPinnedOnly] = useState(false);
  const [sortBy, setSortBy] = useState('newest');

  useEffect(() => {
    loadTemplates();
    loadRecordings();
    // Poll every 5 seconds
    const interval = setInterval(loadRecordings, 5000);
    return () => clearInterval(interval);
  }, [searchQuery, selectedTemplate, selectedStatus, showPinnedOnly, sortBy]);

  const loadTemplates = async () => {
    try {
      const data = await templatesApi.list();
      setTemplates(data);
    } catch (error) {
      console.error('Failed to load templates:', error);
    }
  };

  const loadRecordings = async () => {
    try {
      setLoading(true);
      const data = await recordingsApi.list({
        template_code: selectedTemplate || undefined,
        status: selectedStatus || undefined,
        pinned: showPinnedOnly,
        q: searchQuery || undefined,
        limit: 20,
      });
      setRecordings(data.items);
    } catch (error) {
      console.error('Failed to load recordings:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSignOut = () => {
    clearAuth();
    router.push('/');
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'completed':
        return (
          <span className="inline-flex items-center rounded-full bg-emerald-50 dark:bg-emerald-900/30 px-2 py-1 text-xs font-medium text-emerald-700 dark:text-emerald-400 ring-1 ring-inset ring-emerald-600/20">
            Completed
          </span>
        );
      case 'processing':
        return (
          <span className="inline-flex items-center gap-1 rounded-full bg-blue-50 dark:bg-blue-900/30 px-2 py-1 text-xs font-medium text-blue-700 dark:text-blue-400 ring-1 ring-inset ring-blue-600/20">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-blue-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-blue-500"></span>
            </span>
            Processing
          </span>
        );
      case 'draft':
        return (
          <span className="inline-flex items-center rounded-full bg-slate-100 dark:bg-slate-800 px-2 py-1 text-xs font-medium text-slate-600 dark:text-slate-300 ring-1 ring-inset ring-slate-500/10">
            Draft
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center rounded-full bg-emerald-50 dark:bg-emerald-900/30 px-2 py-1 text-xs font-medium text-emerald-700 dark:text-emerald-400 ring-1 ring-inset ring-emerald-600/20">
            Completed
          </span>
        );
    }
  };

  const getTemplateIcon = (templateCode: string) => {
    switch (templateCode) {
      case 'classroom':
        return <School className="text-[18px]" />;
      case 'meeting':
        return <Group className="text-[18px]" />;
      case 'interview':
        return <Mic className="text-[18px]" />;
      case 'brainstorm':
        return <Tag className="text-[18px]" />;
      default:
        return <Tag className="text-[18px]" />;
    }
  };

  const getTemplateColor = (templateCode: string) => {
    switch (templateCode) {
      case 'classroom':
        return 'bg-blue-100 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400';
      case 'meeting':
        return 'bg-amber-100 dark:bg-amber-900/30 text-amber-600 dark:text-amber-400';
      case 'interview':
        return 'bg-purple-100 dark:bg-purple-900/30 text-purple-600 dark:text-purple-400';
      case 'brainstorm':
        return 'bg-pink-100 dark:bg-pink-900/30 text-pink-600 dark:text-pink-400';
      default:
        return 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400';
    }
  };

  const formatDuration = (durationMs: number) => {
    const minutes = Math.floor(durationMs / 60000);
    const seconds = Math.floor((durationMs % 60000) / 1000);
    return `${minutes}m ${seconds}s`;
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

    if (diffDays > 0) {
      return `${diffDays} days ago`;
    } else if (diffHours > 0) {
      return `${diffHours} hours ago`;
    } else {
      return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
    }
  };

  return (
    <div className="bg-[#f6f6f8] dark:bg-[#101622] text-slate-900 dark:text-white overflow-hidden h-screen flex flex-col">
      {/* Top Navigation Bar */}
      <header className="flex items-center justify-between whitespace-nowrap border-b border-solid border-slate-200 dark:border-slate-800 bg-white dark:bg-[#1e293b] px-6 py-3 shrink-0 z-20">
        <div className="flex items-center gap-8 w-1/3">
          <div className="flex items-center gap-2 text-slate-900 dark:text-white">
            <div className="size-8 text-[#135bec] flex items-center justify-center bg-[#135bec]/10 rounded-lg">
              <span className="material-symbols-outlined text-2xl">graphic_eq</span>
            </div>
            <h2 className="text-xl font-bold leading-tight tracking-[-0.015em]">OmniScribe</h2>
          </div>
        </div>
        <div className="flex w-1/3 justify-center">
          <label className="flex flex-col min-w-40 h-10 w-full max-w-md relative group">
            <div className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-[#135bec] transition-colors">
              <Search className="h-5 w-5" />
            </div>
            <input 
              className="form-input flex w-full min-w-0 flex-1 resize-none overflow-hidden rounded-lg text-slate-900 dark:text-white focus:outline-0 focus:ring-2 focus:ring-[#135bec]/20 border-none bg-slate-100 dark:bg-slate-800 focus:bg-white dark:focus:bg-slate-900 h-full placeholder:text-slate-400 px-4 pl-10 text-sm font-normal leading-normal transition-all" 
              placeholder="Search recordings..." 
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </label>
        </div>
        <div className="flex w-1/3 justify-end items-center gap-4">
          <button 
            onClick={() => router.push('/record/new')}
            className="flex items-center justify-center gap-2 overflow-hidden rounded-lg h-10 px-4 bg-[#135bec] hover:bg-[#135bec]/90 transition-colors text-white text-sm font-bold leading-normal tracking-[0.015em] shadow-sm hover:shadow-md"
          >
            <Plus className="h-5 w-5" />
            <span className="truncate">New Recording</span>
          </button>
          <div className="h-8 w-px bg-slate-200 dark:bg-slate-700 mx-2"></div>
          <button className="bg-center bg-no-repeat aspect-square bg-cover rounded-full size-10 ring-2 ring-transparent hover:ring-[#135bec]/20 transition-all cursor-pointer relative">
            <div className="absolute bottom-0 right-0 size-3 bg-green-500 border-2 border-white dark:border-[#1e293b] rounded-full"></div>
          </button>
        </div>
      </header>

      <div className="flex flex-1 overflow-hidden relative">
        {/* Sidebar Navigation */}
        <aside className="w-64 bg-white dark:bg-[#1e293b] border-r border-slate-200 dark:border-slate-800 flex flex-col justify-between p-4 shrink-0 hidden md:flex h-full overflow-y-auto">
          <div className="flex flex-col gap-6">
            <div className="flex flex-col gap-1">
              <p className="px-3 text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">My Library</p>
              <a 
                onClick={() => { setSelectedTemplate(null); setShowPinnedOnly(false); }}
                className={`flex items-center gap-3 px-3 py-2 rounded-lg ${!selectedTemplate && !showPinnedOnly ? 'bg-[#135bec]/10 text-[#135bec]' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-900 dark:hover:text-white'} transition-colors group`}
              >
                <FolderOpen className="fill-1" />
                <p className="text-sm font-semibold leading-normal">All Recordings</p>
              </a>
              <a 
                onClick={() => { setSelectedTemplate('classroom'); setShowPinnedOnly(false); }}
                className={`flex items-center gap-3 px-3 py-2 rounded-lg ${selectedTemplate === 'classroom' ? 'bg-[#135bec]/10 text-[#135bec]' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-900 dark:hover:text-white'} transition-colors group`}
              >
                <School />
                <p className="text-sm font-medium leading-normal">Classroom</p>
              </a>
              <a 
                onClick={() => { setSelectedTemplate('meeting'); setShowPinnedOnly(false); }}
                className={`flex items-center gap-3 px-3 py-2 rounded-lg ${selectedTemplate === 'meeting' ? 'bg-[#135bec]/10 text-[#135bec]' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-900 dark:hover:text-white'} transition-colors group`}
              >
                <Group />
                <p className="text-sm font-medium leading-normal">Meeting</p>
              </a>
              <a 
                onClick={() => { setSelectedTemplate('interview'); setShowPinnedOnly(false); }}
                className={`flex items-center gap-3 px-3 py-2 rounded-lg ${selectedTemplate === 'interview' ? 'bg-[#135bec]/10 text-[#135bec]' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-900 dark:hover:text-white'} transition-colors group`}
              >
                <Mic />
                <p className="text-sm font-medium leading-normal">Interview</p>
              </a>
              <a 
                onClick={() => { setSelectedTemplate('brainstorm'); setShowPinnedOnly(false); }}
                className={`flex items-center gap-3 px-3 py-2 rounded-lg ${selectedTemplate === 'brainstorm' ? 'bg-[#135bec]/10 text-[#135bec]' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-900 dark:hover:text-white'} transition-colors group`}
              >
                <Tag />
                <p className="text-sm font-medium leading-normal">General</p>
              </a>
            </div>
            <div className="h-px bg-slate-200 dark:bg-slate-800 mx-3"></div>
            <div className="flex flex-col gap-1">
              <p className="px-3 text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Pinned</p>
              {recordings.filter(r => r.is_pinned).slice(0, 2).map((recording) => (
                <a 
                  key={recording.id}
                  onClick={() => router.push(`/record/${recording.id}`)}
                  className="flex items-center gap-3 px-3 py-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-900 dark:hover:text-white transition-colors group"
                >
                  <Star className="text-orange-500" />
                  <p className="text-sm font-medium leading-normal truncate">{recording.title}</p>
                </a>
              ))}
            </div>
          </div>
          <div className="flex flex-col gap-1 mt-auto">
            <a 
              onClick={() => router.push('/settings')}
              className="flex items-center gap-3 px-3 py-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-900 dark:hover:text-white transition-colors group"
            >
              <Settings />
              <p className="text-sm font-medium leading-normal">Settings</p>
            </a>
          </div>
        </aside>

        {/* Main Content Area */}
        <main className="flex-1 flex flex-col min-w-0 overflow-hidden bg-[#f6f6f8] dark:bg-[#101622]">
          <div className="flex-1 overflow-y-auto p-8">
            <div className="max-w-[1200px] mx-auto w-full flex flex-col gap-6">
              {/* Page Header & Filters */}
              <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
                <h1 className="text-slate-900 dark:text-white text-3xl font-bold leading-tight tracking-tight">All Recordings</h1>
                <div className="flex items-center gap-3 flex-wrap">
                  {/* Chips */}
                  <div className="flex gap-2">
                    <button 
                      onClick={() => setSelectedTemplate(selectedTemplate === null ? 'meeting' : null)}
                      className={`flex h-9 items-center justify-center gap-x-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 pl-3 pr-2 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors shadow-sm ${selectedTemplate ? 'border-[#135bec]' : ''}`}
                    >
                      <p className="text-slate-700 dark:text-slate-200 text-sm font-medium">Template</p>
                      <span className="material-symbols-outlined text-slate-400 text-[20px]">expand_more</span>
                    </button>
                    <button 
                      onClick={() => setSelectedStatus(selectedStatus === 'completed' ? null : 'completed')}
                      className={`flex h-9 items-center justify-center gap-x-2 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 pl-3 pr-2 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors shadow-sm ${selectedStatus ? 'border-[#135bec]' : ''}`}
                    >
                      <p className="text-slate-700 dark:text-slate-200 text-sm font-medium">Status</p>
                      <span className="material-symbols-outlined text-slate-400 text-[20px]">expand_more</span>
                    </button>
                  </div>
                  <div className="h-6 w-px bg-slate-300 dark:bg-slate-700 mx-1 hidden sm:block"></div>
                  {/* Sort */}
                  <div className="relative">
                    <select 
                      value={sortBy}
                      onChange={(e) => setSortBy(e.target.value)}
                      className="appearance-none flex h-9 w-40 items-center justify-between rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 pl-3 pr-8 text-sm font-medium text-slate-700 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-[#135bec]/20 hover:bg-slate-50 dark:hover:bg-slate-700 shadow-sm cursor-pointer"
                    >
                      <option value="newest">Newest first</option>
                      <option value="oldest">Oldest first</option>
                      <option value="duration_asc">Duration (asc)</option>
                      <option value="duration_desc">Duration (desc)</option>
                    </select>
                    <span className="material-symbols-outlined absolute right-2 top-1/2 -translate-y-1/2 pointer-events-none text-slate-400 text-[20px]">sort</span>
                  </div>
                </div>
              </div>

              {/* Recording Cards Grid */}
              {loading ? (
                <div className="flex items-center justify-center py-20">
                  <div className="inline-block animate-spin rounded-full h-8 w-8 border-4 border-slate-200 border-t-[#135bec]"></div>
                </div>
              ) : recordings.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-20 bg-white dark:bg-[#1e293b] rounded-xl border border-dashed border-slate-300 dark:border-slate-700 mt-8">
                  <div className="size-48 bg-contain bg-center bg-no-repeat mb-6 opacity-80"></div>
                  <h3 className="text-xl font-bold text-slate-900 dark:text-white mb-2">No recordings yet</h3>
                  <p className="text-slate-500 dark:text-slate-400 text-center max-w-sm mb-8">Record your first audio to get AI-powered notes, summaries, and action items.</p>
                  <button 
                    onClick={() => router.push('/record/new')}
                    className="flex items-center justify-center gap-2 rounded-lg h-12 px-6 bg-[#135bec] hover:bg-[#135bec]/90 transition-colors text-white font-bold shadow-md"
                  >
                    <Mic />
                    Start your first recording
                  </button>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
                  {recordings.map((recording) => (
                    <div 
                      key={recording.id}
                      onClick={() => router.push(`/record/${recording.id}`)}
                      className="group relative flex flex-col gap-4 p-5 rounded-xl bg-white dark:bg-[#1e293b] border border-slate-200 dark:border-slate-800 hover:border-[#135bec]/50 dark:hover:border-[#135bec]/50 hover:shadow-lg transition-all cursor-pointer"
                    >
                      <div className="flex justify-between items-start">
                        <div className={`size-10 rounded-full ${getTemplateColor(recording.template_code)} flex items-center justify-center shrink-0`}>
                          {getTemplateIcon(recording.template_code)}
                        </div>
                        <div className="flex items-center gap-2">
                          {getStatusBadge(recording.status)}
                          <button className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 p-1 rounded hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors">
                            <MoreVertical className="h-5 w-5" />
                          </button>
                        </div>
                      </div>
                      <div>
                        <h3 className="text-lg font-bold text-slate-900 dark:text-white line-clamp-2 mb-1 group-hover:text-[#135bec] transition-colors">{recording.title}</h3>
                        <p className="text-sm text-slate-500 dark:text-slate-400">Recorded with {recording.template_code} Template</p>
                      </div>
                      <div className="mt-auto pt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs font-medium text-slate-500 dark:text-slate-400">
                        <div className="flex items-center gap-1.5">
                          <Calendar className="h-4 w-4" />
                          <span>{formatDate(recording.created_at)}</span>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <Clock className="h-4 w-4" />
                          <span>{formatDuration(recording.duration_ms)}</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
            {/* Footer for spacing */}
            <div className="h-12"></div>
          </div>
        </main>
      </div>
    </div>
  );
}
