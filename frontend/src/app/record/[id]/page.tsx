'use client';

import { useEffect, useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { recordingsApi, transcriptsApi, insightsApi, jobsApi, exportApi } from '@/lib/api';
import { useTranscriptsStore, useInsightsStore } from '@/lib/store';
import { ArrowLeft, Edit, Download, CheckCircle, RefreshCw, ClipboardList, Check } from 'lucide-react';

export default function RecordingDetailPage() {
  const router = useRouter();
  const params = useParams();
  const recordingId = params.id as string;
  
  const { transcripts, setTranscript } = useTranscriptsStore();
  const { insights, setInsight } = useInsightsStore();
  
  const [recording, setRecording] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'transcript' | 'insights'>('transcript');
  const [exportFormat, setExportFormat] = useState<'pdf' | 'markdown' | 'json' | 'txt'>('pdf');
  const [showExportDropdown, setShowExportDropdown] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    loadRecording();
    loadTranscript();
    loadInsights();
    // Poll every 5 seconds
    const interval = setInterval(() => {
      loadRecording();
      loadTranscript();
      loadInsights();
    }, 5000);
    return () => clearInterval(interval);
  }, [recordingId]);

  const loadRecording = async () => {
    try {
      const data = await recordingsApi.get(recordingId);
      setRecording(data);
    } catch (error) {
      console.error('Failed to load recording:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadTranscript = async () => {
    try {
      const data = await transcriptsApi.getByRecording(recordingId);
      if (data) {
        setTranscript(recordingId, data);
      }
    } catch (error) {
      console.error('Failed to load transcript:', error);
    }
  };

  const loadInsights = async () => {
    try {
      const data = await insightsApi.getByRecording(recordingId);
      if (data) {
        setInsight(recordingId, data);
      }
    } catch (error) {
      console.error('Failed to load insights:', error);
    }
  };

  const handleStartTranscription = async () => {
    try {
      await jobsApi.startTranscription(recordingId);
      loadRecording();
    } catch (error) {
      console.error('Failed to start transcription:', error);
      alert('Failed to start transcription. Please try again.');
    }
  };

  const handleStartInsights = async () => {
    try {
      await jobsApi.startInsights(recordingId);
      loadRecording();
    } catch (error) {
      console.error('Failed to start insights:', error);
      alert('Failed to start insights. Please try again.');
    }
  };

  const handleExport = async (format: 'pdf' | 'markdown' | 'json' | 'txt') => {
    try {
      const blob = await exportApi.exportRecording(recordingId, format);
      
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${recording?.title || 'recording'}.${format}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Export failed:', error);
      alert('Export failed. Please try again.');
    }
    setShowExportDropdown(false);
  };

  const formatDuration = (durationMs: number) => {
    const minutes = Math.floor(durationMs / 60000);
    const seconds = Math.floor((durationMs % 60000) / 1000);
    return `${minutes}m ${seconds}s`;
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', { 
      month: 'short', 
      day: 'numeric', 
      year: 'numeric' 
    });
  };

  const transcript = transcripts.get(recordingId);
  const insight = insights.get(recordingId);

  if (loading) {
    return (
      <div className="min-h-screen bg-[#f6f6f8] dark:bg-[#101622] flex items-center justify-center">
        <div className="inline-block animate-spin rounded-full h-8 w-8 border-4 border-slate-200 border-t-[#135bec]"></div>
      </div>
    );
  }

  return (
    <div className="bg-[#f6f6f8] dark:bg-[#101622] font-display text-slate-900 dark:text-white antialiased transition-colors duration-200 flex flex-col min-h-screen">
      <header className="flex items-center justify-between whitespace-nowrap border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-6 py-4 sticky top-0 z-50">
        <div className="flex items-center gap-3">
          <div className="flex items-center justify-center size-10 bg-[#135bec]/10 rounded-lg text-[#135bec]">
            <span className="material-symbols-outlined text-[28px]">graphic_eq</span>
          </div>
          <h2 className="text-slate-900 dark:text-white text-xl font-bold tracking-tight">OmniScribe</h2>
        </div>
        <div className="flex items-center gap-4">
          <button className="size-9 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden flex items-center justify-center hover:ring-2 hover:ring-[#135bec]/20 transition-all">
            <span className="material-symbols-outlined text-slate-500 dark:text-slate-400 text-xl">person</span>
          </button>
        </div>
      </header>

      <main className="flex-1 flex flex-col items-center py-6 px-4 sm:px-6 lg:px-8">
        <div className="w-full max-w-6xl flex flex-col gap-6">
          <button 
            onClick={() => router.push('/dashboard')}
            className="inline-flex items-center gap-2 text-slate-500 hover:text-[#135bec] dark:text-slate-400 dark:hover:text-[#135bec] transition-colors text-sm font-medium self-start"
          >
            <ArrowLeft className="text-lg" />
            Back to Dashboard
          </button>

          <div className="flex flex-col md:flex-row md:items-start justify-between gap-4">
            <div className="flex-1">
              <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white mb-3">{recording?.title || 'Untitled Recording'}</h1>
              <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm text-slate-500 dark:text-slate-400">
                <div className="flex items-center gap-2">
                  <span className="material-symbols-outlined text-[18px]">school</span>
                  <span className="font-medium text-slate-700 dark:text-slate-300">{recording?.template_code || 'General'}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="material-symbols-outlined text-[18px]">calendar_today</span>
                  <span>{formatDate(recording?.created_at)}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="material-symbols-outlined text-[18px]">schedule</span>
                  <span>{formatDuration(recording?.duration_ms || 0)}</span>
                </div>
                <div className="flex items-center gap-2 px-2 py-0.5 rounded-full bg-emerald-50 dark:bg-emerald-900/20 border border-emerald-100 dark:border-emerald-900/50">
                  <CheckCircle className="text-[16px] text-emerald-600 dark:text-emerald-400" />
                  <span className="text-xs font-semibold text-emerald-700 dark:text-emerald-400 uppercase tracking-wider">Processed</span>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <button className="h-10 px-4 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-sm font-medium hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors flex items-center gap-2">
                <Edit className="text-[18px]" />
                Edit
              </button>
              <div className="relative group">
                <button 
                  onClick={() => setShowExportDropdown(!showExportDropdown)}
                  className="h-10 px-4 rounded-lg bg-[#135bec] hover:bg-[#135bec]/90 text-white text-sm font-medium shadow-sm transition-colors flex items-center gap-2"
                >
                  <Download className="text-[18px]" />
                  Export
                  <span className="material-symbols-outlined text-[18px]">expand_more</span>
                </button>
                {showExportDropdown && (
                  <div className="absolute right-0 top-full mt-2 w-48 bg-white dark:bg-slate-800 rounded-lg shadow-xl border border-slate-100 dark:border-slate-700 z-20">
                    <div className="py-1">
                      <button 
                        onClick={() => handleExport('pdf')}
                        className="block w-full text-left px-4 py-2 text-sm text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700"
                      >
                        Export as PDF
                      </button>
                      <button 
                        onClick={() => handleExport('markdown')}
                        className="block w-full text-left px-4 py-2 text-sm text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700"
                      >
                        Export as Markdown
                      </button>
                      <button 
                        onClick={() => handleExport('json')}
                        className="block w-full text-left px-4 py-2 text-sm text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700"
                      >
                        Export as JSON
                      </button>
                      <button 
                        onClick={() => handleExport('txt')}
                        className="block w-full text-left px-4 py-2 text-sm text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700"
                      >
                        Export as TXT
                      </button>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>

          <div className="bg-white dark:bg-slate-900 rounded-xl shadow-sm border border-slate-200 dark:border-slate-800 p-4 sm:p-5 flex flex-col sm:flex-row items-center gap-5">
            <button className="size-12 rounded-full bg-[#135bec] hover:bg-[#135bec]/90 text-white flex items-center justify-center shadow-lg shadow-[#135bec]/20 transition-transform hover:scale-105 flex-shrink-0">
              <span className="material-symbols-outlined text-2xl ml-0.5">play_arrow</span>
            </button>
            <div className="flex-1 w-full flex flex-col gap-2">
              <div className="h-10 flex items-center gap-0.5 w-full opacity-60">
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-3"></div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-5"></div>
                <div className="w-1 bg-[#135bec] rounded-full h-8"></div>
                <div className="w-1 bg-[#135bec] rounded-full h-6"></div>
                <div className="w-1 bg-[#135bec] rounded-full h-4"></div>
                <div className="w-1 bg-[#135bec] rounded-full h-7"></div>
                <div className="w-1 bg-[#135bec] rounded-full h-9"></div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-5"></div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-3"></div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-4"></div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-2"></div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-6"></div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-8"></div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-4"></div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-3"></div>
                <div className="flex-1 h-0.5 bg-slate-200 dark:bg-slate-700 rounded relative">
                  <div className="absolute left-0 top-1/2 -translate-y-1/2 size-3 bg-white border-2 border-[#135bec] rounded-full shadow cursor-pointer hover:scale-125 transition-transform" style={{ left: '35%' }}></div>
                </div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-6"></div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-3"></div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-4"></div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-2"></div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-4"></div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-6"></div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-3"></div>
                <div className="w-1 bg-slate-300 dark:bg-slate-600 rounded-full h-4"></div>
              </div>
              <div className="flex items-center justify-between text-xs font-medium text-slate-500 dark:text-slate-400">
                <span>15:42</span>
                <span>{formatDuration(recording?.duration_ms || 0)}</span>
              </div>
            </div>
            <div className="flex items-center gap-2 sm:gap-4 border-l border-slate-200 dark:border-slate-800 pl-2 sm:pl-4 sm:ml-2">
              <button className="text-xs font-bold text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 px-2 py-1 rounded transition-colors">1x</button>
              <div className="group relative flex items-center">
                <button className="text-slate-500 dark:text-slate-400 hover:text-[#135bec] transition-colors">
                  <span className="material-symbols-outlined">volume_up</span>
                </button>
              </div>
            </div>
          </div>

          <div className="bg-white dark:bg-slate-900 rounded-xl shadow-sm border border-slate-200 dark:border-slate-800 overflow-hidden flex flex-col min-h-[600px]">
            <div className="flex border-b border-slate-200 dark:border-slate-800">
              <button
                onClick={() => setActiveTab('transcript')}
                className={`cursor-pointer px-8 py-4 text-sm font-semibold border-b-2 transition-all ${
                  activeTab === 'transcript'
                    ? 'border-[#135bec] text-[#135bec]'
                    : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200'
                }`}
              >
                Transcript
              </button>
              <button
                onClick={() => setActiveTab('insights')}
                className={`cursor-pointer px-8 py-4 text-sm font-semibold border-b-2 transition-all ${
                  activeTab === 'insights'
                    ? 'border-[#135bec] text-[#135bec]'
                    : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200'
                }`}
              >
                Insights
              </button>
              <div className="flex-1"></div>
              <div className="pr-4 flex items-center">
                {activeTab === 'insights' && (
                  <button 
                    onClick={handleStartInsights}
                    className="text-xs text-[#135bec] font-medium hover:bg-[#135bec]/5 px-3 py-1.5 rounded-lg border border-[#135bec]/20 transition-colors flex items-center gap-1"
                  >
                    <RefreshCw className="text-[16px]" /> Regenerate
                  </button>
                )}
              </div>
            </div>

            {activeTab === 'transcript' && (
              <div className="flex-1 p-0">
                <div className="h-full flex flex-col">
                  <div className="flex items-center justify-between p-4 bg-slate-50 dark:bg-slate-800/50 border-b border-slate-100 dark:border-slate-800">
                    <div className="relative w-full max-w-sm">
                      <span className="material-symbols-outlined absolute left-3 top-2.5 text-slate-400 text-[20px]">search</span>
                      <input 
                        className="w-full pl-10 pr-4 py-2 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 focus:ring-1 focus:ring-[#135bec] focus:border-[#135bec]" 
                        placeholder="Search transcript..." 
                        type="text"
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                      />
                    </div>
                    <button className="text-slate-500 hover:text-[#135bec] text-sm flex items-center gap-1">
                      <Download className="text-[18px]" /> Download
                    </button>
                  </div>
                  <div className="flex-1 overflow-y-auto p-6 space-y-6">
                    {transcript && transcript.segments && transcript.segments.length > 0 ? (
                      transcript.segments.map((segment: any, index: number) => (
                        <div key={index} className="flex gap-4 group">
                          <div className="w-16 flex-shrink-0 text-xs font-mono text-slate-400 pt-1 group-hover:text-[#135bec] transition-colors cursor-pointer">
                            {segment.start}
                          </div>
                          <div className="flex-1">
                            <p className="text-sm font-bold text-slate-900 dark:text-white mb-1">{segment.speaker || 'Speaker'}</p>
                            <p className="text-slate-600 dark:text-slate-300 leading-relaxed text-[15px]">{segment.text}</p>
                          </div>
                        </div>
                      ))
                    ) : (
                      <div className="flex items-center justify-center py-20">
                        {recording?.status === 'transcribed' ? (
                          <button 
                            onClick={handleStartTranscription}
                            className="px-6 py-3 bg-[#135bec] hover:bg-[#135bec]/90 text-white rounded-lg font-medium transition-colors"
                          >
                            Start Transcription
                          </button>
                        ) : (
                          <div className="text-center">
                            <div className="inline-block animate-spin rounded-full h-8 w-8 border-4 border-slate-200 border-t-[#135bec]"></div>
                            <p className="mt-4 text-slate-500">Loading transcript...</p>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'insights' && (
              <div className="flex-1 bg-slate-50/50 dark:bg-slate-900/50 p-6 sm:p-8 overflow-y-auto">
                <div className="flex items-center justify-between mb-8">
                  <div className="flex items-center gap-2">
                    <span className="material-symbols-outlined text-[#135bec]">auto_awesome</span>
                    <h3 className="text-lg font-bold text-slate-900 dark:text-white">AI Generated Insights</h3>
                  </div>
                </div>
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <div className="lg:col-span-2 bg-white dark:bg-slate-800 p-6 rounded-xl border border-slate-200 dark:border-slate-700 shadow-sm">
                    <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-4">Executive Summary</h4>
                    <p className="text-slate-700 dark:text-slate-300 leading-relaxed">
                      {insight?.summary || 'No summary available yet.'}
                    </p>
                  </div>
                  <div className="lg:col-span-1 bg-white dark:bg-slate-800 p-6 rounded-xl border border-slate-200 dark:border-slate-700 shadow-sm">
                    <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-4">Key Takeaways</h4>
                    <ul className="space-y-3">
                      {insight?.key_points && insight.key_points.length > 0 ? (
                        insight.key_points.map((point: string, index: number) => (
                          <li key={index} className="flex items-start gap-3">
                            <Check className="text-emerald-500 text-[20px] mt-0.5" />
                            <span className="text-slate-700 dark:text-slate-300 text-sm">{point}</span>
                          </li>
                        ))
                      ) : (
                        <li className="text-slate-500 text-sm">No key points available yet.</li>
                      )}
                    </ul>
                  </div>
                  <div className="lg:col-span-2 bg-indigo-50 dark:bg-indigo-900/20 p-5 rounded-xl border border-indigo-100 dark:border-indigo-900/50 flex items-start gap-4">
                    <div className="p-2 bg-indigo-100 dark:bg-indigo-800 rounded-lg text-indigo-600 dark:text-indigo-300">
                      <ClipboardList />
                    </div>
                    <div>
                      <h4 className="font-bold text-indigo-900 dark:text-indigo-200 text-sm">Suggested Action Item</h4>
                      <p className="text-indigo-800 dark:text-indigo-300 text-sm mt-1">
                        {insight?.action_items && insight.action_items.length > 0 
                          ? insight.action_items[0] 
                          : 'No action items available yet.'}
                      </p>
                    </div>
                    <button className="ml-auto text-xs font-semibold bg-white dark:bg-slate-800 text-indigo-600 dark:text-indigo-400 px-3 py-2 rounded border border-indigo-200 dark:border-indigo-800 hover:bg-indigo-50 dark:hover:bg-slate-700 transition-colors">
                      Add to Tasks
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </main>

      <footer className="py-6 text-center mt-auto border-t border-slate-200 dark:border-slate-800">
        <p className="text-xs text-slate-400 dark:text-slate-600">© 2023 OmniScribe Inc. All rights reserved.</p>
      </footer>
    </div>
  );
}
