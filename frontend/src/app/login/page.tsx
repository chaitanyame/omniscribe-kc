'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useAuthStore } from '@/lib/store';
import { authApi } from '@/lib/api';

export default function LoginPage() {
  const router = useRouter();
  const setAuth = useAuthStore((state) => state.setAuth);
  
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [showPassword, setShowPassword] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    try {
      setLoading(true);
      const result = await authApi.signIn(email, password);
      setAuth(result.access_token, result.user.id);
      router.push('/dashboard');
    } catch (err: any) {
      setError(err.response?.data?.error?.message || 'Invalid email or password. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleSignIn = async () => {
    // Google OAuth integration
    window.location.href = `${process.env.NEXT_PUBLIC_AUTH_URL}/auth/v1/authorize?provider=google&redirect_to=${encodeURIComponent(window.location.origin + '/auth/callback')}`;
  };

  return (
    <div className="flex min-h-screen w-full flex-row bg-[#f6f6f8] dark:bg-[#101622]">
      {/* Left Column: Brand/Visual */}
      <div className="relative hidden lg:flex w-1/2 flex-col justify-between overflow-hidden bg-[#101622]">
        <div className="absolute inset-0 z-0">
          <div 
            className="h-full w-full bg-cover bg-center opacity-80 mix-blend-overlay"
            style={{ backgroundImage: 'url("https://lh3.googleusercontent.com/aida-public/AB6AXuD24XHsvbnnoJilYg0q5ymkPUR-DBNlY1J0-dN-qCxVPnppnF-WDCqCpvLOIYe5hzFZCrMfrFH3W-4Kcw2Pd477dW136oP7GF-KNK2O2ial1yMDvvEBZZOHevQTDp_O4e-td3Pu3WCeHKTNYGi5OFlmeiEAA8mLGkFRgCkzbqyqE8s9tVqNBXYCw9cFZP03QTud3CYZSyuV95-bVXSFPqgwgfGDHKI3pHgbc-jH8TROsRpUocIKPF05UXHzOv2ZTtrX-AU4vhX1eqs")' }}
          ></div>
          {/* Gradient Overlay */}
          <div className="absolute inset-0 bg-gradient-to-t from-[#135bec]/90 to-[#101622]/80 mix-blend-multiply"></div>
        </div>
        <div className="relative z-10 p-12">
          <div className="flex items-center gap-3 text-white">
            <div className="size-8">
              <svg className="text-white" fill="currentColor" viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg">
                <path clipRule="evenodd" d="M39.475 21.6262C40.358 21.4363 40.6863 21.5589 40.7581 21.5934C40.7876 21.655 40.8547 21.857 40.8082 22.3336C40.7408 23.0255 40.4502 24.0046 39.8572 25.2301C38.6799 27.6631 36.5085 30.6631 33.5858 33.5858C30.6631 36.5085 27.6632 38.6799 25.2301 39.8572C24.0046 40.4502 23.0255 40.7407 22.3336 40.8082C21.8571 40.8547 21.6551 40.7875 21.5934 40.7581C21.5589 40.6863 21.4363 40.358 21.6262 39.475C21.8562 38.4054 22.4689 36.9657 23.5038 35.2817C24.7575 33.2417 26.5497 30.9744 28.7621 28.762C30.9744 26.5497 33.2417 24.7574 35.2817 23.5037C36.9657 22.4689 38.4054 21.8562 39.475 21.6262ZM4.41189 29.2403L18.7597 43.5881C19.8813 44.7097 21.4027 44.9179 22.7217 44.7893C24.0585 44.659 25.5148 44.1631 26.9723 43.4579C29.9052 42.0387 33.2618 39.5667 36.4142 36.4142C39.5667 33.2618 42.0387 29.9052 43.4579 26.9723C44.1631 25.5148 44.659 24.0585 44.7893 22.7217C44.9179 21.4027 44.7097 19.8813 43.5881 18.7597L29.2403 4.41187C27.8527 3.02428 25.8765 3.02573 24.2861 3.36776C22.6081 3.72863 20.7334 4.58419 18.8396 5.74801C16.4978 7.18716 13.9881 9.18353 11.5858 11.5858C9.18354 13.988 7.18717 16.4978 5.74802 18.8396C4.58421 20.7334 3.72865 22.6081 3.36778 24.2861C3.02574 25.8765 3.02429 27.8527 4.41189 29.2403Z" fillRule="evenodd"></path>
              </svg>
            </div>
            <span className="text-2xl font-bold tracking-tight">OmniScribe</span>
          </div>
        </div>
        <div className="relative z-10 p-12 mb-8">
          <blockquote className="text-xl font-medium leading-relaxed text-white">
            "OmniScribe has completely transformed how our team documents meetings. The accuracy is unmatched."
          </blockquote>
          <div className="mt-4 flex items-center gap-4">
            <div 
              className="h-10 w-10 rounded-full bg-cover bg-center"
              style={{ backgroundImage: 'url("https://lh3.googleusercontent.com/aida-public/AB6AXuBgx2rLV_kLjnhcz4Me-fHuxlTT2DCZkOodL_-qrik-7aJYmpk6SttXyAkC4ItIcGmvYmVUAB1tC1fFlRdKxZ6x9K8KNKXOACUyw0DV-38xOoLD4jfBSTBnhgVASDrjJ9Dmc3gK298hmP_xyq8eSfKQo_JyqG2ixsEtww30xlO4G1UVmVRLDjvPkP8cbOHfJXFnh54w7StLC8okAU_Lgpci55Slg0znbHNpj4LpTMij3n-kMPWea9pRCO1asM6WmVSpX8pjrV6tr1M")' }}
            ></div>
            <div>
              <p className="text-sm font-bold text-white">Sarah Jenkins</p>
              <p className="text-xs text-white/80">Product Manager at TechFlow</p>
            </div>
          </div>
        </div>
      </div>

      {/* Right Column: Login Form */}
      <div className="flex w-full lg:w-1/2 flex-col justify-center px-6 py-12 lg:px-24 xl:px-32">
        {/* Mobile Logo */}
        <div className="lg:hidden flex items-center gap-2 mb-8 justify-center text-[#135bec] dark:text-white">
          <div className="size-6">
            <svg fill="currentColor" viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg">
              <path clipRule="evenodd" d="M39.475 21.6262C40.358 21.4363 40.6863 21.5589 40.7581 21.5934C40.7876 21.655 40.8547 21.857 40.8082 22.3336C40.7408 23.0255 40.4502 24.0046 39.8572 25.2301C38.6799 27.6631 36.5085 30.6631 33.5858 33.5858C30.6631 36.5085 27.6632 38.6799 25.2301 39.8572C24.0046 40.4502 23.0255 40.7407 22.3336 40.8082C21.8571 40.8547 21.6551 40.7875 21.5934 40.7581C21.5589 40.6863 21.4363 40.358 21.6262 39.475C21.8562 38.4054 22.4689 36.9657 23.5038 35.2817C24.7575 33.2417 26.5497 30.9744 28.7621 28.762C30.9744 26.5497 33.2417 24.7574 35.2817 23.5037C36.9657 22.4689 38.4054 21.8562 39.475 21.6262ZM4.41189 29.2403L18.7597 43.5881C19.8813 44.7097 21.4027 44.9179 22.7217 44.7893C24.0585 44.659 25.5148 44.1631 26.9723 43.4579C29.9052 42.0387 33.2618 39.5667 36.4142 36.4142C39.5667 33.2618 42.0387 29.9052 43.4579 26.9723C44.1631 25.5148 44.659 24.0585 44.7893 22.7217C44.9179 21.4027 44.7097 19.8813 43.5881 18.7597L29.2403 4.41187C27.8527 3.02428 25.8765 3.02573 24.2861 3.36776C22.6081 3.72863 20.7334 4.58419 18.8396 5.74801C16.4978 7.18716 13.9881 9.18353 11.5858 11.5858C9.18354 13.988 7.18717 16.4978 5.74802 18.8396C4.58421 20.7334 3.72865 22.6081 3.36778 24.2861C3.02574 25.8765 3.02429 27.8527 4.41189 29.2403Z" fillRule="evenodd"></path>
            </svg>
          </div>
          <h2 className="text-lg font-bold">OmniScribe</h2>
        </div>

        <div className="mb-10 text-center lg:text-left">
          <h1 className="text-3xl font-bold tracking-tight text-[#0d121b] dark:text-white">Welcome back</h1>
          <p className="mt-2 text-[#4f5b6e] dark:text-[#9ca3af]">Continue your transcription journey</p>
        </div>

        <div className="space-y-6">
          {/* Social Login */}
          <button 
            onClick={handleGoogleSignIn}
            className="relative flex w-full items-center justify-center gap-3 rounded-lg border border-[#e7ebf3] dark:border-[#2a3447] bg-white dark:bg-[#1a2233] px-4 py-3 text-sm font-semibold text-[#0d121b] dark:text-white transition-colors hover:bg-[#f6f6f8] dark:hover:bg-[#101622] focus:outline-none focus:ring-2 focus:ring-[#135bec] focus:ring-offset-2 dark:focus:ring-offset-[#101622]"
          >
            <svg className="h-5 w-5" viewBox="0 0 24 24">
              <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"></path>
              <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"></path>
              <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" fill="#FBBC05"></path>
              <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"></path>
            </svg>
            <span>Sign in with Google</span>
          </button>

          {/* Divider */}
          <div className="relative flex items-center py-2">
            <div className="grow border-t border-[#e7ebf3] dark:border-[#2a3447]"></div>
            <span className="mx-4 shrink-0 text-xs font-medium text-[#4f5b6e] dark:text-[#9ca3af] uppercase tracking-wider">Or</span>
            <div className="grow border-t border-[#e7ebf3] dark:border-[#2a3447]"></div>
          </div>

          {/* Email Form */}
          <form onSubmit={handleSubmit} className="space-y-5">
            {/* Error Message Placeholder (Hidden by default) */}
            {error && (
              <div className="rounded-lg bg-red-50 dark:bg-red-900/20 p-3 text-sm text-red-600 dark:text-red-400 border border-red-200 dark:border-red-800">
                <div className="flex items-center gap-2">
                  <span className="material-symbols-outlined text-lg">error</span>
                  <span>{error}</span>
                </div>
              </div>
            )}

            <div className="space-y-2">
              <label className="text-sm font-medium leading-none peer-disabled:cursor-not-allowed peer-disabled:opacity-70 text-[#0d121b] dark:text-white" htmlFor="email">Email Address</label>
              <div className="relative">
                <input 
                  className="flex h-12 w-full rounded-lg border border-[#e7ebf3] dark:border-[#2a3447] bg-white dark:bg-[#1a2233] px-3 py-2 text-sm text-[#0d121b] dark:text-white placeholder:text-[#4f5b6e] focus:outline-none focus:ring-2 focus:ring-[#135bec] focus:border-transparent transition-all" 
                  id="email" 
                  placeholder="name@example.com" 
                  required 
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
                <span className="material-symbols-outlined absolute right-3 top-3 text-[#4f5b6e] pointer-events-none select-none">mail</span>
              </div>
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <label className="text-sm font-medium leading-none text-[#0d121b] dark:text-white" htmlFor="password">Password</label>
                <a className="text-sm font-medium text-[#135bec] hover:text-[#135bec]/80 transition-colors" href="#">Forgot password?</a>
              </div>
              <div className="relative group">
                <input 
                  className="flex h-12 w-full rounded-lg border border-[#e7ebf3] dark:border-[#2a3447] bg-white dark:bg-[#1a2233] px-3 py-2 text-sm text-[#0d121b] dark:text-white placeholder:text-[#4f5b6e] focus:outline-none focus:ring-2 focus:ring-[#135bec] focus:border-transparent transition-all" 
                  id="password" 
                  placeholder="Enter your password" 
                  required 
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                <button 
                  className="absolute right-3 top-2.5 text-[#4f5b6e] hover:text-[#0d121b] dark:hover:text-white transition-colors focus:outline-none" 
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                >
                  <span className="material-symbols-outlined text-xl">{showPassword ? 'visibility' : 'visibility_off'}</span>
                </button>
              </div>
            </div>

            <button 
              type="submit"
              disabled={loading}
              className="w-full flex justify-center items-center h-12 rounded-lg bg-[#135bec] text-white text-sm font-bold tracking-wide hover:bg-[#135bec]/90 focus:outline-none focus:ring-2 focus:ring-[#135bec] focus:ring-offset-2 dark:focus:ring-offset-[#101622] transition-all shadow-md shadow-[#135bec]/20 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              Sign In
              {/* Spinner Icon (Hidden by default) */}
              {loading && <span className="material-symbols-outlined animate-spin ml-2 text-lg">progress_activity</span>}
            </button>
          </form>

          <p className="text-center text-sm text-[#4f5b6e] dark:text-[#9ca3af]">
            Don't have an account? 
            <a className="font-bold text-[#135bec] hover:underline transition-all" href="/signup">Sign up</a>
          </p>
        </div>

        {/* Footer Links */}
        <div className="mt-12 flex justify-center gap-6 text-xs text-[#4f5b6e]">
          <a className="hover:text-[#0d121b] dark:hover:text-white transition-colors" href="#">Privacy Policy</a>
          <a className="hover:text-[#0d121b] dark:hover:text-white transition-colors" href="#">Terms of Service</a>
          <a className="hover:text-[#0d121b] dark:hover:text-white transition-colors" href="#">Help Center</a>
        </div>
      </div>
    </div>
  );
}
