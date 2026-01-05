'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useAuthStore } from '@/lib/store';
import { authApi } from '@/lib/api';

export default function SignupPage() {
  const router = useRouter();
  const setAuth = useAuthStore((state) => state.setAuth);
  
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [agreeTerms, setAgreeTerms] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Password strength calculation
  const getPasswordStrength = (pwd: string) => {
    let strength = 0;
    if (pwd.length >= 8) strength++;
    if (/[a-z]/.test(pwd)) strength++;
    if (/[A-Z]/.test(pwd)) strength++;
    if (/[0-9]/.test(pwd)) strength++;
    if (/[^a-zA-Z0-9]/.test(pwd)) strength++;
    return strength;
  };

  const passwordStrength = getPasswordStrength(password);
  const strengthLabels = ['Weak', 'Fair', 'Good', 'Strong', 'Very Strong'];
  const strengthColors = ['bg-red-400', 'bg-orange-400', 'bg-yellow-400', 'bg-green-400', 'bg-emerald-400'];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (password !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    if (!agreeTerms) {
      setError('Please agree to the Terms of Service and Privacy Policy');
      return;
    }

    try {
      setLoading(true);
      const result = await authApi.signUp(email, password);
      setAuth(result.access_token, result.user.id);
      router.push('/dashboard');
    } catch (err: any) {
      setError(err.response?.data?.error?.message || 'Failed to create account. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleSignup = async () => {
    // Google OAuth integration
    window.location.href = `${process.env.NEXT_PUBLIC_AUTH_URL}/auth/v1/authorize?provider=google&redirect_to=${encodeURIComponent(window.location.origin + '/auth/callback')}`;
  };

  return (
    <div className="min-h-screen flex flex-col lg:flex-row w-full bg-[#f6f6f8] dark:bg-[#101622]">
      {/* Left Column: Visual Branding (Hidden on small screens) */}
      <div className="hidden lg:flex lg:w-1/2 relative bg-[#101622] items-center justify-center p-12 overflow-hidden">
        {/* Background Image with Overlay */}
        <div className="absolute inset-0 z-0">
          <img 
            className="w-full h-full object-cover opacity-40 mix-blend-overlay" 
            src="https://lh3.googleusercontent.com/aida-public/AB6AXuA_-ojBnZlV2oeSeKTh5GGC5N4m5znoG2dcYQ_nqpmSmQOJO42HuYHqxkdO3Dqf3aF8BYwiIdIknELqm5itY0DI3R7QbGtadJnKE8bUI4Y8JD0zoBJE7TjoQtO0_kGRajGrR3yw55ygRxBedexy91arEk2it7EsoNP795ANpr9C5TxwJCVKn6fARGx1w0xMCxm8PNUCPgcWDDcmTaYJAJfQjB8tXGSOkseOKo8_JDDzs6XRYdyIIaBcyOsOxfXont1qioEYfLD1FPM"
            alt="Abstract gradient background with blue and purple tones representing sound waves"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-[#101622]/90 via-[#101622]/50 to-[#135bec]/20"></div>
        </div>
        {/* Content */}
        <div className="relative z-10 w-full max-w-lg flex flex-col justify-between h-full py-10">
          {/* Brand Logo Top Left */}
          <div className="flex items-center gap-3 text-white mb-auto">
            <div className="size-8 text-[#135bec]">
              <svg fill="currentColor" viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg">
                <path clipRule="evenodd" d="M39.475 21.6262C40.358 21.4363 40.6863 21.5589 40.7581 21.5934C40.7876 21.655 40.8547 21.857 40.8082 22.3336C40.7408 23.0255 40.4502 24.0046 39.8572 25.2301C38.6799 27.6631 36.5085 30.6631 33.5858 33.5858C30.6631 36.5085 27.6632 38.6799 25.2301 39.8572C24.0046 40.4502 23.0255 40.7407 22.3336 40.8082C21.8571 40.8547 21.6551 40.7875 21.5934 40.7581C21.5589 40.6863 21.4363 40.358 21.6262 39.475C21.8562 38.4054 22.4689 36.9657 23.5038 35.2817C24.7575 33.2417 26.5497 30.9744 28.7621 28.762C30.9744 26.5497 33.2417 24.7574 35.2817 23.5037C36.9657 22.4689 38.4054 21.8562 39.475 21.6262ZM4.41189 29.2403L18.7597 43.5881C19.8813 44.7097 21.4027 44.9179 22.7217 44.7893C24.0585 44.659 25.5148 44.1631 26.9723 43.4579C29.9052 42.0387 33.2618 39.5667 36.4142 36.4142C39.5667 33.2618 42.0387 29.9052 43.4579 26.9723C44.1631 25.5148 44.659 24.0585 44.7893 22.7217C44.9179 21.4027 44.7097 19.8813 43.5881 18.7597L29.2403 4.41187C27.8527 3.02428 25.8765 3.02573 24.2861 3.36776C22.6081 3.72863 20.7334 4.58419 18.8396 5.74801C16.4978 7.18716 13.9881 9.18353 11.5858 11.5858C9.18354 13.988 7.18717 16.4978 5.74802 18.8396C4.58421 20.7334 3.72865 22.6081 3.36778 24.2861C3.02574 25.8765 3.02429 27.8527 4.41189 29.2403Z" fillRule="evenodd"></path>
              </svg>
            </div>
            <span className="text-xl font-bold tracking-tight">OmniScribe</span>
          </div>
          {/* Value Prop Center */}
          <div className="space-y-6">
            <blockquote className="text-3xl md:text-4xl font-bold leading-tight tracking-tight text-white">
              "OmniScribe turns our chaotic brainstorming sessions into structured, actionable notes instantly."
            </blockquote>
            <div className="flex items-center gap-4">
              <div 
                className="size-10 rounded-full bg-slate-700 bg-cover bg-center"
                style={{ backgroundImage: 'url("https://lh3.googleusercontent.com/aida-public/AB6AXuC8JUPAPD5SBZn9QzDscT5U4nAS0xQaob66mtv9f3WbdUbjFXXvQryS5MPU4cJiO5l0J8WFxe2HrMgE2Reh3lERQvfI0jgsxMvAyq7XY_Ft0UMbzbleSXu7iRIrRE7x1GWvKlw2IbOwgqW6zCisHovzwAHNJCKEGaB6kfOKQ49bfyATEFViNK9rKgPZEM8RhoUjL5K-4JuiAYpT98Ii6qRDq18nicj8C94Oo-jy3ofQc2-aBleFKFCQLliOEI1ZGPN5kZ8M0tEbU7c")' }}
              ></div>
              <div>
                <p className="font-semibold text-white">Sarah Chen</p>
                <p className="text-sm text-slate-400">Product Lead at TechFlow</p>
              </div>
            </div>
          </div>
          {/* Footer Bottom */}
          <div className="mt-auto pt-10 flex gap-6 text-sm text-slate-400 font-medium">
            <a className="hover:text-white transition-colors" href="#">About Us</a>
            <a className="hover:text-white transition-colors" href="#">Enterprise</a>
            <a className="hover:text-white transition-colors" href="#">Help</a>
          </div>
        </div>
      </div>

      {/* Right Column: Form */}
      <div className="w-full lg:w-1/2 flex flex-col items-center justify-center p-6 sm:p-12 overflow-y-auto">
        <div className="w-full max-w-[440px] flex flex-col gap-6">
          {/* Mobile Header Logo */}
          <div className="lg:hidden flex items-center gap-2 mb-2 text-slate-900 dark:text-white">
            <div className="size-8 text-[#135bec]">
              <svg fill="currentColor" viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg">
                <path clipRule="evenodd" d="M39.475 21.6262C40.358 21.4363 40.6863 21.5589 40.7581 21.5934C40.7876 21.655 40.8547 21.857 40.8082 22.3336C40.7408 23.0255 40.4502 24.0046 39.8572 25.2301C38.6799 27.6631 36.5085 30.6631 33.5858 33.5858C30.6631 36.5085 27.6632 38.6799 25.2301 39.8572C24.0046 40.4502 23.0255 40.7407 22.3336 40.8082C21.8571 40.8547 21.6551 40.7875 21.5934 40.7581C21.5589 40.6863 21.4363 40.358 21.6262 39.475C21.8562 38.4054 22.4689 36.9657 23.5038 35.2817C24.7575 33.2417 26.5497 30.9744 28.7621 28.762C30.9744 26.5497 33.2417 24.7574 35.2817 23.5037C36.9657 22.4689 38.4054 21.8562 39.475 21.6262ZM4.41189 29.2403L18.7597 43.5881C19.8813 44.7097 21.4027 44.9179 22.7217 44.7893C24.0585 44.659 25.5148 44.1631 26.9723 43.4579C29.9052 42.0387 33.2618 39.5667 36.4142 36.4142C39.5667 33.2618 42.0387 29.9052 43.4579 26.9723C44.1631 25.5148 44.659 24.0585 44.7893 22.7217C44.9179 21.4027 44.7097 19.8813 43.5881 18.7597L29.2403 4.41187C27.8527 3.02428 25.8765 3.02573 24.2861 3.36776C22.6081 3.72863 20.7334 4.58419 18.8396 5.74801C16.4978 7.18716 13.9881 9.18353 11.5858 11.5858C9.18354 13.988 7.18717 16.4978 5.74802 18.8396C4.58421 20.7334 3.72865 22.6081 3.36778 24.2861C3.02574 25.8765 3.02429 27.8527 4.41189 29.2403Z" fillRule="evenodd"></path>
              </svg>
            </div>
            <h2 className="text-xl font-bold tracking-tight">OmniScribe</h2>
          </div>

          {/* Headlines */}
          <div className="flex flex-col gap-2">
            <h1 className="text-[#0d121b] dark:text-white text-3xl font-bold leading-tight tracking-[-0.033em]">Get started with OmniScribe</h1>
            <p className="text-[#4c669a] dark:text-slate-400 text-base font-normal leading-normal">Transcribe meetings and generate notes in seconds.</p>
          </div>

          {/* Social Button */}
          <button 
            onClick={handleGoogleSignup}
            className="relative flex w-full items-center justify-center gap-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 p-3 hover:bg-slate-50 dark:hover:bg-slate-700 transition-colors h-12"
          >
            <svg aria-hidden="true" className="h-5 w-5" viewBox="0 0 24 24">
              <path d="M12.0003 20.45c4.656 0 8.556-3.218 9.974-7.568h-9.974v-4.637h15.297c.148.802.228 1.638.228 2.502 0 8.536-6.144 14.59-15.525 14.59-8.586 0-15.545-6.959-15.545-15.545s6.959-15.545 15.545-15.545c4.015 0 7.68 1.442 10.536 4.09l-3.557 3.557c-1.47-1.397-3.83-2.697-6.979-2.697-5.918 0-10.74 4.821-10.74 10.74 0 5.919 4.822 10.74 10.74 10.74z" fill="currentColor"></path>
            </svg>
            <span className="text-sm font-semibold text-slate-700 dark:text-white">Sign up with Google</span>
          </button>

          {/* Divider */}
          <div className="relative flex items-center py-2">
            <div className="flex-grow border-t border-slate-200 dark:border-slate-700"></div>
            <span className="flex-shrink-0 mx-4 text-xs font-medium text-slate-400 uppercase tracking-wide">or sign up with email</span>
            <div className="flex-grow border-t border-slate-200 dark:border-slate-700"></div>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} className="flex flex-col gap-4">
            {/* Full Name */}
            <div className="flex flex-col gap-1.5">
              <label className="text-[#0d121b] dark:text-slate-200 text-sm font-medium leading-normal">Full Name</label>
              <input 
                className="flex w-full rounded-lg border border-[#cfd7e7] dark:border-slate-600 bg-transparent px-4 py-3 text-sm placeholder:text-[#4c669a] focus:border-[#135bec] focus:outline-none focus:ring-1 focus:ring-[#135bec] dark:text-white dark:bg-slate-800/50" 
                placeholder="Jane Doe" 
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
              />
            </div>

            {/* Email */}
            <div className="flex flex-col gap-1.5">
              <label className="text-[#0d121b] dark:text-slate-200 text-sm font-medium leading-normal">Email Address</label>
              <input 
                className="flex w-full rounded-lg border border-[#cfd7e7] dark:border-slate-600 bg-transparent px-4 py-3 text-sm placeholder:text-[#4c669a] focus:border-[#135bec] focus:outline-none focus:ring-1 focus:ring-[#135bec] dark:text-white dark:bg-slate-800/50" 
                placeholder="jane@example.com" 
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>

            {/* Password */}
            <div className="flex flex-col gap-1.5">
              <label className="text-[#0d121b] dark:text-slate-200 text-sm font-medium leading-normal">Password</label>
              <div className="relative">
                <input 
                  className="flex w-full rounded-lg border border-[#cfd7e7] dark:border-slate-600 bg-transparent px-4 py-3 text-sm placeholder:text-[#4c669a] focus:border-[#135bec] focus:outline-none focus:ring-1 focus:ring-[#135bec] dark:text-white dark:bg-slate-800/50 pr-10" 
                  placeholder="Min. 8 characters" 
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                />
                <button 
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition-colors" 
                  type="button"
                >
                  <span className="material-symbols-outlined text-[20px]">visibility_off</span>
                </button>
              </div>
              {/* Password Strength Meter */}
              <div className="mt-1">
                <div className="flex gap-1 h-1 w-full mb-1">
                  {[1, 2, 3, 4, 5].map((i) => (
                    <div 
                      key={i}
                      className={`h-full w-1/4 rounded-full ${i <= passwordStrength ? strengthColors[Math.min(passwordStrength - 1, 4)] : 'bg-slate-200 dark:bg-slate-700'}`}
                    ></div>
                  ))}
                </div>
                <p className={`text-xs font-medium ${passwordStrength >= 3 ? 'text-green-500' : 'text-orange-500'}`}>
                  Strength: {strengthLabels[Math.min(passwordStrength, 4)]}
                </p>
              </div>
            </div>

            {/* Confirm Password */}
            <div className="flex flex-col gap-1.5">
              <label className="text-[#0d121b] dark:text-slate-200 text-sm font-medium leading-normal">Confirm Password</label>
              <input 
                className="flex w-full rounded-lg border border-[#cfd7e7] dark:border-slate-600 bg-transparent px-4 py-3 text-sm placeholder:text-[#4c669a] focus:border-[#135bec] focus:outline-none focus:ring-1 focus:ring-[#135bec] dark:text-white dark:bg-slate-800/50" 
                placeholder="Re-enter password" 
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                required
              />
            </div>

            {/* Terms Checkbox */}
            <div className="flex items-start gap-3 mt-2">
              <div className="flex h-5 items-center">
                <input 
                  className="h-4 w-4 rounded border-slate-300 text-[#135bec] focus:ring-[#135bec] dark:border-slate-600 dark:bg-slate-800" 
                  id="terms" 
                  type="checkbox"
                  checked={agreeTerms}
                  onChange={(e) => setAgreeTerms(e.target.checked)}
                />
              </div>
              <label className="text-sm leading-tight text-slate-500 dark:text-slate-400" htmlFor="terms">
                I agree to <a className="font-medium text-[#135bec] hover:underline" href="#">Terms of Service</a> and <a className="font-medium text-[#135bec] hover:underline" href="#">Privacy Policy</a>.
              </label>
            </div>

            {/* Error Message */}
            {error && (
              <div className="rounded-lg bg-red-50 dark:bg-red-900/20 p-3 text-sm text-red-600 dark:text-red-400 border border-red-200 dark:border-red-800">
                <div className="flex items-center gap-2">
                  <span className="material-symbols-outlined text-lg">error</span>
                  <span>{error}</span>
                </div>
              </div>
            )}

            {/* Submit Button */}
            <button 
              type="submit"
              disabled={loading}
              className="mt-4 flex w-full cursor-pointer items-center justify-center overflow-hidden rounded-lg h-12 px-5 bg-[#135bec] hover:bg-[#104bc2] text-white gap-2 text-base font-bold leading-normal tracking-[0.015em] transition-all shadow-md shadow-[#135bec]/20 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <span className="truncate">{loading ? 'Creating Account...' : 'Create Account'}</span>
            </button>
          </form>

          {/* Sign In Link */}
          <p className="text-center text-sm text-slate-500 dark:text-slate-400">
            Already have an account? 
            <a className="font-bold text-[#135bec] hover:underline" href="/login">Sign in</a>
          </p>
        </div>
      </div>
    </div>
  );
}
