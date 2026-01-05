'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { recordingsApi, uploadsApi } from '@/lib/api';
import { Mic, Upload, ArrowLeft } from 'lucide-react';

export default function NewRecordingPage() {
  const router = useRouter();
  const [title, setTitle] = useState('');
  const [templateCode, setTemplateCode] = useState('lecture');
  const [recording, setRecording] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [micReady, setMicReady] = useState(true);

  useEffect(() => {
    // Check microphone availability
    if (typeof window !== 'undefined' && navigator.mediaDevices) {
      navigator.mediaDevices.getUserMedia({ audio: true })
        .then(() => setMicReady(true))
        .catch(() => setMicReady(false));
    }
  }, []);

  useEffect(() => {
    let interval: NodeJS.Timeout;
    if (recording) {
      interval = setInterval(() => {
        setRecordingTime(prev => prev + 1);
      }, 1000);
    }
    return () => clearInterval(interval);
  }, [recording]);

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream);
      const chunks: Blob[] = [];

      mediaRecorder.ondataavailable = (e) => {
        chunks.push(e.data);
      };

      mediaRecorder.onstop = async () => {
        const blob = new Blob(chunks, { type: 'audio/webm' });
        const file = new File([blob], 'recording.webm', { type: 'audio/webm' });
        await handleFileUpload(file);
      };

      mediaRecorder.start();
      setRecording(true);
      setRecordingTime(0);

      // Store the recorder reference for stopping
      (window as any).currentMediaRecorder = mediaRecorder;
    } catch (error) {
      console.error('Error starting recording:', error);
      alert('Failed to start recording. Please check your microphone permissions.');
    }
  };

  const stopRecording = () => {
    if ((window as any).currentMediaRecorder) {
      (window as any).currentMediaRecorder.stop();
      setRecording(false);
    }
  };

  const handleFileUpload = async (file: File) => {
    try {
      setUploading(true);
      setUploadProgress(0);

      // Create recording metadata
      const recordingData = await recordingsApi.create(
        title || 'Untitled Recording',
        templateCode,
      );

      // Initiate multipart upload
      const uploadInit = await uploadsApi.initMultipart({
        filename: file.name,
        mime_type: file.type,
        file_size: file.size,
        duration_ms: recordingTime * 1000,
        template_code: templateCode,
      });

      const { upload_id, presigned_parts, part_size } = uploadInit.multipart;
      const totalParts = Math.ceil(file.size / part_size);

      // Upload parts
      const uploadedParts: Array<{ part_number: number; etag: string }> = [];
      for (let i = 0; i < totalParts; i++) {
        const partNumber = i + 1;
        const start = i * part_size;
        const end = Math.min(start + part_size, file.size);
        const part = file.slice(start, end);

        const partUrl = presigned_parts[i].url;
        const response = await fetch(partUrl, {
          method: 'PUT',
          body: part,
          headers: { 'Content-Type': file.type },
        });

        const etag = response.headers.get('ETag') || '';
        uploadedParts.push({ part_number: partNumber, etag });

        setUploadProgress(Math.round(((i + 1) / totalParts) * 100));
      }

      // Complete upload
      await uploadsApi.completeMultipart(upload_id, { parts: uploadedParts });
      router.push(`/record/${recordingData.id}`);
    } catch (error) {
      console.error('Upload failed:', error);
      alert('Failed to upload file. Please try again.');
    } finally {
      setUploading(false);
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      handleFileUpload(file);
    }
  };

  const formatTime = (seconds: number) => {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;
    return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="bg-[#f6f6f8] dark:bg-[#101622] font-display text-slate-900 dark:text-white antialiased transition-colors duration-200">
      <div className="flex min-h-screen flex-col">
        {/* Top Navigation */}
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

        {/* Main Content */}
        <main className="flex-1 flex flex-col items-center py-8 px-4 sm:px-6">
          <div className="w-full max-w-[640px] flex flex-col gap-6">
            {/* Back Link */}
            <a 
              onClick={() => router.push('/dashboard')}
              className="inline-flex items-center gap-2 text-slate-500 hover:text-[#135bec] dark:text-slate-400 dark:hover:text-[#135bec] transition-colors text-sm font-medium self-start"
            >
              <ArrowLeft className="text-lg" />
              Back to Dashboard
            </a>

            {/* Main Card */}
            <div className="bg-white dark:bg-slate-900 rounded-xl shadow-sm border border-slate-200 dark:border-slate-800 overflow-hidden">
              {/* Header Section */}
              <div className="p-8 pb-4">
                <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white mb-2">New Recording Session</h1>
                <p className="text-slate-500 dark:text-slate-400 text-sm sm:text-base">Configure your session details below or upload an existing file to get started.</p>
              </div>

              {/* Configuration Form */}
              <div className="px-8 py-4 flex flex-col gap-6">
                {/* Template Selector */}
                <div className="flex flex-col gap-2">
                  <label className="text-sm font-semibold text-slate-700 dark:text-slate-300" htmlFor="template-select">
                    Recording Template
                  </label>
                  <div className="relative">
                    <select 
                      value={templateCode}
                      onChange={(e) => setTemplateCode(e.target.value)}
                      className="w-full h-14 pl-4 pr-10 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white focus:border-[#135bec] focus:ring-1 focus:ring-[#135bec] appearance-none transition-colors text-base" 
                      id="template-select"
                    >
                      <option value="classroom">Classroom Lecture</option>
                      <option value="meeting">Team Meeting</option>
                      <option value="interview">1-on-1 Interview</option>
                      <option value="brainstorm">Seminar / Workshop</option>
                      <option value="general">Custom Configuration</option>
                    </select>
                    <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-4 text-slate-500">
                      <span className="material-symbols-outlined">expand_more</span>
                    </div>
                  </div>
                  <p className="text-xs text-slate-400 dark:text-slate-500">Optimizes transcription accuracy based on setting.</p>
                </div>

                {/* Title Input */}
                <div className="flex flex-col gap-2">
                  <label className="text-sm font-semibold text-slate-700 dark:text-slate-300" htmlFor="session-title">
                    Session Title <span className="font-normal text-slate-400">(Optional)</span>
                  </label>
                  <input 
                    className="w-full h-14 px-4 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white placeholder:text-slate-400 focus:border-[#135bec] focus:ring-1 focus:ring-[#135bec] transition-colors text-base" 
                    id="session-title"
                    placeholder="e.g., Biology 101 - Week 3"
                    type="text"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                  />
                </div>
              </div>

              {/* Primary Action */}
              <div className="px-8 pt-4 pb-6">
                <button 
                  onClick={startRecording}
                  disabled={!micReady}
                  className="w-full h-14 bg-[#135bec] hover:bg-[#104bc2] text-white rounded-lg font-bold text-lg tracking-wide shadow-lg shadow-[#135bec]/20 hover:shadow-[#135bec]/40 transition-all flex items-center justify-center gap-3 group disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <div className="size-8 rounded-full bg-white/20 flex items-center justify-center group-hover:scale-110 transition-transform">
                    <Mic className="text-white" style={{ fontSize: '20px' }} />
                  </div>
                  START RECORDING
                </button>
                {/* Microphone Check Hint */}
                <div className="flex items-center justify-center gap-2 mt-4 text-xs text-emerald-600 dark:text-emerald-400 font-medium">
                  <span className="material-symbols-outlined text-sm">check_circle</span>
                  {micReady ? 'Microphone ready' : 'Microphone not available'}
                </div>
              </div>
            </div>

            {/* Divider */}
            <div className="relative flex py-2 items-center">
              <div className="flex-grow border-t border-slate-300 dark:border-slate-700"></div>
              <span className="flex-shrink-0 mx-4 text-slate-400 dark:text-slate-500 text-sm font-medium">OR</span>
              <div className="flex-grow border-t border-slate-300 dark:border-slate-700"></div>
            </div>

            {/* Upload Section */}
            <div className="bg-white dark:bg-slate-900 rounded-xl border border-dashed border-slate-300 dark:border-slate-700 p-8 flex flex-col sm:flex-row items-center justify-between gap-6 hover:border-[#135bec]/50 dark:hover:border-[#135bec]/50 transition-colors group cursor-pointer">
              <div className="flex items-center gap-4">
                <div className="size-12 rounded-full bg-slate-100 dark:bg-slate-800 flex items-center justify-center group-hover:bg-[#135bec]/10 transition-colors">
                  <Upload className="text-slate-500 dark:text-slate-400 group-hover:text-[#135bec]" />
                </div>
                <div className="flex flex-col">
                  <h3 className="text-base font-semibold text-slate-900 dark:text-white">Upload Audio File</h3>
                  <p className="text-sm text-slate-500 dark:text-slate-400">MP3, WAV, or M4A supported</p>
                </div>
              </div>
              <input 
                type="file"
                accept="audio/*"
                onChange={handleFileSelect}
                disabled={uploading}
                className="hidden"
                id="file-upload"
              />
              <label 
                htmlFor="file-upload"
                className="px-6 py-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 hover:bg-slate-50 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 font-medium text-sm transition-colors whitespace-nowrap"
              >
                Browse Files
              </label>
            </div>

            {/* Upload Progress */}
            {uploading && (
              <div className="mt-6">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-slate-700 dark:text-slate-300">Uploading...</span>
                  <span className="text-sm font-medium text-slate-700 dark:text-slate-300">{uploadProgress}%</span>
                </div>
                <div className="w-full h-2 bg-slate-200 dark:bg-slate-700 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-[#135bec] transition-all duration-300"
                    style={{ width: `${uploadProgress}%` }}
                  ></div>
                </div>
              </div>
            )}
          </div>
        </main>

        {/* Footer / Copyright */}
        <footer className="py-6 text-center">
          <p className="text-xs text-slate-400 dark:text-slate-600">© 2023 OmniScribe Inc. All rights reserved.</p>
        </footer>
      </div>
    </div>
  );
}
