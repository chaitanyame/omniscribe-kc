'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { useAuthStore, usePreferencesStore } from '@/lib/store';
import { settingsApi, authApi } from '@/lib/api';
import { User, Moon, Sun, Monitor, Trash2 } from 'lucide-react';

export default function SettingsPage() {
  const router = useRouter();
  const clearAuth = useAuthStore((state) => state.clearAuth);
  const { preferences, setPreferences } = usePreferencesStore();
  
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [deleteConfirmation, setDeleteConfirmation] = useState('');

  const [theme, setTheme] = useState('system');
  const [defaultTemplateCode, setDefaultTemplateCode] = useState('general');
  const [transcriptionLanguageCode, setTranscriptionLanguageCode] = useState('en-us');
  const [preferredAiModel, setPreferredAiModel] = useState('gpt-4o');
  const [autoInsights, setAutoInsights] = useState(true);

  useEffect(() => {
    loadPreferences();
  }, []);

  const loadPreferences = async () => {
    try {
      setLoading(true);
      const prefs = await settingsApi.getPreferences();
      setPreferences(prefs);
      setTheme(prefs.theme || 'system');
      setDefaultTemplateCode(prefs.default_template_code || 'general');
      setTranscriptionLanguageCode(prefs.transcription_language_code || 'en-us');
      setPreferredAiModel(prefs.preferred_ai_model || 'gpt-4o');
      setAutoInsights(prefs.auto_insights !== undefined ? prefs.auto_insights : true);
    } catch (error) {
      console.error('Failed to load preferences:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);

    try {
      await settingsApi.updatePreferences({
        theme,
        default_template_code: defaultTemplateCode,
        transcription_language_code: transcriptionLanguageCode,
        preferred_ai_model: preferredAiModel,
        auto_insights: autoInsights,
      });
      setPreferences({
        ...preferences!,
        theme,
        default_template_code: defaultTemplateCode,
        transcription_language_code: transcriptionLanguageCode,
        preferred_ai_model: preferredAiModel,
        auto_insights: autoInsights,
      });
    } catch (error) {
      console.error('Failed to save preferences:', error);
      alert('Failed to save preferences. Please try again.');
    } finally {
      setSaving(false);
    }
  };

  const handleSignOut = () => {
    clearAuth();
    authApi.signOut();
    router.push('/');
  };

  const handleDeleteAccount = async () => {
    if (deleteConfirmation !== 'DELETE') {
      alert('Please type "DELETE" to confirm account deletion.');
      return;
    }

    if (!confirm('Are you sure you want to delete your account? This action cannot be undone.')) {
      return;
    }

    try {
      await settingsApi.deleteAccount(deleteConfirmation);
      handleSignOut();
    } catch (error) {
      console.error('Failed to delete account:', error);
      alert('Failed to delete account. Please try again.');
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#f6f6f8] dark:bg-[#101622] flex items-center justify-center">
        <div className="inline-block animate-spin rounded-full h-8 w-8 border-4 border-slate-200 border-t-[#135bec]"></div>
      </div>
    );
  }

  return (
    <div className="bg-[#f6f6f8] dark:bg-[#101622] text-[#0d121b] dark:text-white transition-colors duration-200">
      {/* Top Navigation */}
      <header className="sticky top-0 z-50 w-full border-b border-[#e7ebf3] dark:border-[#2d3748] bg-white/80 dark:bg-[#1a212e]/80 backdrop-blur-md">
        <div className="px-6 md:px-10 py-3 mx-auto max-w-7xl flex items-center justify-between">
          <div className="flex items-center gap-4">
            {/* Logo Icon */}
            <div className="size-8 text-[#135bec] flex items-center justify-center rounded-lg bg-[#135bec]/10">
              <span className="material-symbols-outlined text-[20px]">mic</span>
            </div>
            <h2 className="text-lg font-bold tracking-tight">OmniScribe</h2>
          </div>
          <div className="flex items-center gap-6">
            <nav className="hidden md:flex items-center gap-6">
              <a className="text-sm font-medium hover:text-[#135bec] transition-colors" href="/dashboard">Dashboard</a>
              <a className="text-sm font-medium hover:text-[#135bec] transition-colors" href="/dashboard">Recordings</a>
              <a className="text-sm font-medium text-[#135bec]" href="#">Settings</a>
            </nav>
            <div className="size-9 rounded-full bg-cover bg-center border border-[#e7ebf3] dark:border-[#2d3748]"></div>
          </div>
        </div>
      </header>

      <main className="flex-1 w-full max-w-4xl mx-auto px-4 py-8 md:px-6 md:py-12">
        {/* Back Button & Page Title */}
        <div className="mb-8">
          <a className="inline-flex items-center gap-2 text-sm font-medium text-[#4c669a] dark:text-[#94a3b8] hover:text-[#135bec] dark:hover:text-[#135bec] mb-4 transition-colors group" href="/dashboard">
            <span className="material-symbols-outlined text-[18px] group-hover:-translate-x-1 transition-transform">arrow_back</span>
            Back to Dashboard
          </a>
          <h1 className="text-3xl md:text-4xl font-black tracking-tight text-[#0d121b] dark:text-white">Settings</h1>
          <p className="mt-2 text-[#4c669a] dark:text-[#94a3b8]">Manage your profile, preferences, and account settings.</p>
        </div>

        <div className="space-y-8">
          {/* SECTION 1: PROFILE */}
          <section className="bg-white dark:bg-[#1a212e] rounded-xl border border-[#e7ebf3] dark:border-[#2d3748] overflow-hidden shadow-sm">
            <div className="px-6 py-4 border-b border-[#e7ebf3] dark:border-[#2d3748]">
              <h2 className="text-lg font-bold">Public Profile</h2>
            </div>
            <div className="p-6 md:p-8 space-y-8">
              {/* Avatar Row */}
              <div className="flex flex-col sm:flex-row items-start sm:items-center gap-6">
                <div className="relative group">
                  <div className="size-24 rounded-full bg-cover bg-center border-4 border-[#f6f6f8] dark:border-[#101622] shadow-md"></div>
                  <button 
                    aria-label="Change avatar"
                    className="absolute bottom-0 right-0 size-8 bg-[#135bec] text-white rounded-full flex items-center justify-center shadow-lg hover:bg-[#104bc2] transition-colors"
                  >
                    <span className="material-symbols-outlined text-[16px]">edit</span>
                  </button>
                </div>
                <div className="flex-1">
                  <h3 className="text-base font-semibold text-[#0d121b] dark:text-white">Your Avatar</h3>
                  <p className="text-sm text-[#4c669a] dark:text-[#94a3b8] mt-1">This will be displayed on your profile and shared spaces.</p>
                  <div className="mt-3 flex gap-3">
                    <button className="px-4 py-2 text-sm font-medium text-white bg-[#135bec] rounded-lg hover:bg-[#104bc2] transition-colors">Change Picture</button>
                    <button className="px-4 py-2 text-sm font-medium text-[#4c669a] dark:text-[#94a3b8] bg-transparent border border-[#e7ebf3] dark:border-[#2d3748] rounded-lg hover:bg-[#f6f6f8] dark:hover:bg-[#1a212e]/50 transition-colors">Delete</button>
                  </div>
                </div>
              </div>
              {/* Inputs Grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Full Name */}
                <div className="space-y-2">
                  <label className="text-sm font-medium text-[#0d121b] dark:text-white" htmlFor="full-name">Full Name</label>
                  <div className="relative">
                    <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-[#4c669a] dark:text-[#94a3b8] text-[20px]">person</span>
                    <input 
                      className="w-full pl-10 pr-4 py-2.5 bg-[#f6f6f8] dark:bg-[#101622] border border-[#e7ebf3] dark:border-[#2d3748] rounded-lg focus:ring-2 focus:ring-[#135bec] focus:border-[#135bec] text-sm text-[#0d121b] dark:text-white" 
                      id="full-name" 
                      type="text" 
                      value="Sarah Jenkins"
                    />
                  </div>
                </div>
                {/* Email */}
                <div className="space-y-2">
                  <label className="text-sm font-medium text-[#0d121b] dark:text-white" htmlFor="email">Email Address</label>
                  <div className="relative group cursor-not-allowed">
                    <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-[#4c669a] dark:text-[#94a3b8] text-[20px]">mail</span>
                    <input 
                      className="w-full pl-10 pr-10 py-2.5 bg-[#f6f6f8]/50 dark:bg-[#101622]/50 border border-[#e7ebf3] dark:border-[#2d3748] rounded-lg text-sm text-[#4c669a] dark:text-[#94a3b8] cursor-not-allowed" 
                      disabled 
                      id="email" 
                      type="email" 
                      value="sarah.jenkins@omniscribe.app"
                    />
                    <span className="material-symbols-outlined absolute right-3 top-1/2 -translate-y-1/2 text-[#4c669a] dark:text-[#94a3b8] text-[18px]">lock</span>
                  </div>
                  <p className="text-xs text-[#4c669a] dark:text-[#94a3b8]">Email address cannot be changed. Contact support for help.</p>
                </div>
              </div>
            </div>
          </section>

          {/* SECTION 2: PREFERENCES */}
          <section className="bg-white dark:bg-[#1a212e] rounded-xl border border-[#e7ebf3] dark:border-[#2d3748] overflow-hidden shadow-sm">
            <div className="px-6 py-4 border-b border-[#e7ebf3] dark:border-[#2d3748]">
              <h2 className="text-lg font-bold">App Preferences</h2>
            </div>
            <div className="p-6 md:p-8 space-y-8">
              {/* Dropdowns Grid */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {/* Default Template */}
                <div className="space-y-2">
                  <label className="text-sm font-medium text-[#0d121b] dark:text-white" htmlFor="template">Default Template</label>
                  <select 
                    value={defaultTemplateCode}
                    onChange={(e) => setDefaultTemplateCode(e.target.value)}
                    className="w-full px-4 py-2.5 bg-[#f6f6f8] dark:bg-[#101622] border border-[#e7ebf3] dark:border-[#2d3748] rounded-lg focus:ring-2 focus:ring-[#135bec] focus:border-[#135bec] text-sm text-[#0d121b] dark:text-white" 
                    id="template"
                  >
                    <option value="meeting">Standard Meeting</option>
                    <option value="classroom">Class Lecture</option>
                    <option value="interview">Interview</option>
                    <option value="brainstorm">Brainstorming Session</option>
                  </select>
                </div>
                {/* AI Model */}
                <div className="space-y-2">
                  <label className="text-sm font-medium text-[#0d121b] dark:text-white" htmlFor="ai-model">Preferred AI Model</label>
                  <select 
                    value={preferredAiModel}
                    onChange={(e) => setPreferredAiModel(e.target.value)}
                    className="w-full px-4 py-2.5 bg-[#f6f6f8] dark:bg-[#101622] border border-[#e7ebf3] dark:border-[#2d3748] rounded-lg focus:ring-2 focus:ring-[#135bec] focus:border-[#135bec] text-sm text-[#0d121b] dark:text-white" 
                    id="ai-model"
                  >
                    <option value="gpt-4o">Omni Ultra (Best Quality)</option>
                    <option value="gpt-4-turbo">Omni Fast (Speed)</option>
                    <option value="gpt-3.5">Omni Basic (Efficient)</option>
                  </select>
                </div>
                {/* Language */}
                <div className="space-y-2">
                  <label className="text-sm font-medium text-[#0d121b] dark:text-white" htmlFor="language">Transcription Language</label>
                  <select 
                    value={transcriptionLanguageCode}
                    onChange={(e) => setTranscriptionLanguageCode(e.target.value)}
                    className="w-full px-4 py-2.5 bg-[#f6f6f8] dark:bg-[#101622] border border-[#e7ebf3] dark:border-[#2d3748] rounded-lg focus:ring-2 focus:ring-[#135bec] focus:border-[#135bec] text-sm text-[#0d121b] dark:text-white" 
                    id="language"
                  >
                    <option value="en-us">English (US)</option>
                    <option value="en-uk">English (UK)</option>
                    <option value="es">Spanish</option>
                    <option value="fr">French</option>
                    <option value="de">German</option>
                  </select>
                </div>
              </div>
              <div className="h-px bg-[#e7ebf3] dark:bg-[#2d3748] w-full"></div>
              {/* Toggles Section */}
              <div className="space-y-6">
                {/* Theme Toggle */}
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-sm font-semibold text-[#0d121b] dark:text-white">Appearance</h3>
                    <p className="text-xs md:text-sm text-[#4c669a] dark:text-[#94a3b8] mt-1">Customize how OmniScribe looks on your device.</p>
                  </div>
                  <div className="flex bg-[#f6f6f8] dark:bg-[#101622] p-1 rounded-lg border border-[#e7ebf3] dark:border-[#2d3748]">
                    <button 
                      onClick={() => setTheme('light')}
                      className={`px-3 py-1.5 rounded text-sm font-medium flex items-center gap-2 ${theme === 'light' ? 'bg-white dark:bg-[#1a212e] text-[#135bec] shadow-sm' : 'text-[#4c669a] dark:text-[#94a3b8] hover:text-[#135bec]'} transition-colors`}
                    >
                      <Sun className="text-[18px]" />
                      <span className="hidden sm:inline">Light</span>
                    </button>
                    <button 
                      onClick={() => setTheme('dark')}
                      className={`px-3 py-1.5 rounded text-sm font-medium flex items-center gap-2 ${theme === 'dark' ? 'bg-white dark:bg-[#1a212e] text-[#135bec] shadow-sm' : 'text-[#4c669a] dark:text-[#94a3b8] hover:text-[#135bec]'} transition-colors`}
                    >
                      <Moon className="text-[18px]" />
                      <span className="hidden sm:inline">Dark</span>
                    </button>
                    <button 
                      onClick={() => setTheme('system')}
                      className={`px-3 py-1.5 rounded text-sm font-medium flex items-center gap-2 ${theme === 'system' ? 'bg-white dark:bg-[#1a212e] text-[#135bec] shadow-sm' : 'text-[#4c669a] dark:text-[#94a3b8] hover:text-[#135bec]'} transition-colors`}
                    >
                      <Monitor className="text-[18px]" />
                      <span className="hidden sm:inline">System</span>
                    </button>
                  </div>
                </div>
                {/* AI Insights Toggle */}
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-sm font-semibold text-[#0d121b] dark:text-white">Auto-generate Insights</h3>
                    <p className="text-xs md:text-sm text-[#4c669a] dark:text-[#94a3b8] mt-1">Automatically create summaries and action items after recording ends.</p>
                  </div>
                  <label className="relative inline-flex items-center cursor-pointer">
                    <input 
                      checked={autoInsights} 
                      onChange={(e) => setAutoInsights(e.target.checked)}
                      className="sr-only peer" 
                      type="checkbox" 
                      value="" 
                    />
                    <div className="w-11 h-6 bg-[#e7ebf3] peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-[#135bec]/20 dark:peer-focus:ring-[#135bec]/40 rounded-full peer dark:bg-[#2d3748] peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all dark:after:border-gray-600 peer-checked:bg-[#135bec]"></div>
                  </label>
                </div>
              </div>
            </div>
          </section>

          {/* SECTION 3: DANGER ZONE */}
          <section className="bg-white dark:bg-[#1a212e] rounded-xl border border-[#ef4444]/30 overflow-hidden shadow-sm">
            <div className="px-6 py-4 border-b border-[#ef4444]/20 bg-[#ef4444]/5">
              <h2 className="text-lg font-bold text-[#ef4444]">Danger Zone</h2>
            </div>
            <div className="p-6 md:p-8 flex flex-col md:flex-row md:items-center justify-between gap-6">
              <div className="max-w-xl">
                <h3 className="text-base font-bold text-[#0d121b] dark:text-white">Delete Account</h3>
                <p className="text-sm text-[#4c669a] dark:text-[#94a3b8] mt-2">
                  Once you delete your account, there is no going back. All your recordings, transcripts, and generated notes will be permanently removed from our servers.
                </p>
              </div>
              <button 
                onClick={() => setShowDeleteConfirm(true)}
                className="shrink-0 px-6 py-2.5 bg-transparent border border-[#ef4444] text-[#ef4444] font-semibold rounded-lg hover:bg-[#ef4444] hover:text-white transition-all duration-200 text-sm whitespace-nowrap"
              >
                Delete Account
              </button>
            </div>
          </section>

          {/* Save Actions */}
          <div className="flex justify-end pt-4 pb-12">
            <button 
              onClick={handleSave}
              disabled={saving}
              className="px-8 py-3 bg-[#135bec] text-white text-sm font-bold rounded-lg shadow-lg hover:bg-[#104bc2] hover:shadow-xl hover:-translate-y-0.5 transition-all duration-200 flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <span className="material-symbols-outlined text-[20px]">save</span>
              {saving ? 'Saving...' : 'Save Changes'}
            </button>
          </div>
        </div>
      </main>

      {/* Delete Confirmation Modal */}
      {showDeleteConfirm && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white dark:bg-[#1a212e] rounded-2xl shadow-2xl p-8 max-w-md">
            <h3 className="text-xl font-bold text-[#0d121b] dark:text-white mb-4">Delete Account</h3>
            <p className="text-[#4c669a] dark:text-[#94a3b8] mb-6">
              This action cannot be undone. Please type "DELETE" to confirm.
            </p>
            <input 
              type="text"
              value={deleteConfirmation}
              onChange={(e) => setDeleteConfirmation(e.target.value)}
              placeholder="Type DELETE"
              className="w-full px-4 py-3 rounded-lg border border-[#e7ebf3] dark:border-[#2d3748] bg-[#f6f6f8] dark:bg-[#101622] text-[#0d121b] dark:text-white placeholder:text-[#4c669a] dark:placeholder:text-[#94a3b8] focus:border-[#135bec] focus:ring-1 focus:ring-[#135bec] uppercase"
            />
            <div className="flex gap-4 mt-6">
              <button 
                onClick={() => setShowDeleteConfirm(false)}
                className="flex-1 px-4 py-3 bg-[#f6f6f8] dark:bg-[#1a212e] text-[#0d121b] dark:text-white rounded-lg font-medium hover:bg-[#e7ebf3] dark:hover:bg-[#2d3748] transition-colors"
              >
                Cancel
              </button>
              <button 
                onClick={handleDeleteAccount}
                disabled={deleteConfirmation !== 'DELETE'}
                className="flex-1 px-4 py-3 bg-[#ef4444] text-white rounded-lg font-semibold hover:bg-red-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Delete Account
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
