export default function LandingPage() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
      <div className="container mx-auto px-4 py-16">
        <div className="text-center">
          <h1 className="text-5xl font-bold text-white mb-4">
            OmniScribe
          </h1>
          <p className="text-xl text-purple-200 mb-8">
            Transform Your Voice Recordings into Searchable Transcripts and AI-Powered Insights
          </p>
          <div className="flex gap-4 justify-center mb-12">
            <a
              href="/login"
              className="px-6 py-3 bg-purple-600 text-white rounded-lg font-semibold hover:bg-purple-700 transition"
            >
              Sign In
            </a>
            <a
              href="/signup"
              className="px-6 py-3 bg-white text-purple-900 rounded-lg font-semibold hover:bg-purple-50 transition"
            >
              Sign Up
            </a>
          </div>
          <div className="grid md:grid-cols-3 gap-8 max-w-4xl mx-auto">
            <div className="bg-white/10 backdrop-blur-sm rounded-xl p-6 text-white">
              <h3 className="text-xl font-semibold mb-3">🎙️ Record</h3>
              <p className="text-purple-200">
                Capture audio from your browser or upload existing recordings
              </p>
            </div>
            <div className="bg-white/10 backdrop-blur-sm rounded-xl p-6 text-white">
              <h3 className="text-xl font-semibold mb-3">📝 Transcribe</h3>
              <p className="text-purple-200">
                Get accurate transcriptions powered by Faster-Whisper AI
              </p>
            </div>
            <div className="bg-white/10 backdrop-blur-sm rounded-xl p-6 text-white">
              <h3 className="text-xl font-semibold mb-3">💡 Insights</h3>
              <p className="text-purple-200">
                Generate AI-powered summaries, key points, and action items
              </p>
            </div>
          </div>
          <div className="mt-16 text-purple-300">
            <h2 className="text-2xl font-semibold mb-4">Features</h2>
            <ul className="grid md:grid-cols-2 gap-4 max-w-3xl mx-auto">
              <li className="flex items-start gap-3">
                <span className="text-2xl">🔍</span>
                <div>
                  <strong className="block text-white">Full-Text Search</strong>
                  <p className="text-purple-200">Search across all your transcripts</p>
                </div>
              </li>
              <li className="flex items-start gap-3">
                <span className="text-2xl">📂</span>
                <div>
                  <strong className="block text-white">Multiple Export Formats</strong>
                  <p className="text-purple-200">TXT, PDF, Markdown, JSON</p>
                </div>
              </li>
              <li className="flex items-start gap-3">
                <span className="text-2xl">🗂️</span>
                <div>
                  <strong className="block text-white">Template Categories</strong>
                  <p className="text-purple-200">Meeting, Interview, Classroom, Brainstorm</p>
                </div>
              </li>
              <li className="flex items-start gap-3">
                <span className="text-2xl">🔒</span>
                <div>
                  <strong className="block text-white">Self-Hosted</strong>
                  <p className="text-purple-200">Your data stays on your own server</p>
                </div>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
