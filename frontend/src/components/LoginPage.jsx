// frontend/src/components/LoginPage.jsx
import { useState } from 'react';
import { useAuth } from '../contexts/AuthContext';

export default function LoginPage() {
  const { loginWithGoogle, loginWithGithub, loginWithCredentials, registerWithCredentials, authConfig, loading, error: authError } = useAuth();
  const [isSignUp, setIsSignUp] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [localError, setLocalError] = useState(null);

  const error = localError || authError;

  const handleGoogleLogin = () => {
    try {
      loginWithGoogle();
    } catch (err) {
      setLocalError('Failed to initiate Google login. Please try again.');
    }
  };

  const handleGithubLogin = () => {
    try {
      loginWithGithub();
    } catch (err) {
      setLocalError('Failed to initiate GitHub login. Please try again.');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLocalError(null);
    if (!email.trim() || !password.trim()) {
      setLocalError('Please fill in all fields.');
      return;
    }
    if (password.length < 6) {
      setLocalError('Password must be at least 6 characters.');
      return;
    }

    try {
      if (isSignUp) {
        await registerWithCredentials(email, password, name);
      } else {
        await loginWithCredentials(email, password);
      }
    } catch (err) {
      // Errors are handled by Context and displayed in UI
    }
  };

  // Fixed set of particle configurations for visual stability and performance
  const particles = [
    { id: 1, size: 6, left: '8%', delay: '0s', duration: '12s' },
    { id: 2, size: 10, left: '22%', delay: '3s', duration: '16s' },
    { id: 3, size: 5, left: '38%', delay: '1s', duration: '10s' },
    { id: 4, size: 8, left: '52%', delay: '5s', duration: '14s' },
    { id: 5, size: 6, left: '68%', delay: '2s', duration: '13s' },
    { id: 6, size: 12, left: '82%', delay: '7s', duration: '18s' },
    { id: 7, size: 4, left: '14%', delay: '4s', duration: '9s' },
    { id: 8, size: 8, left: '32%', delay: '6s', duration: '15s' },
    { id: 9, size: 9, left: '48%', delay: '2.5s', duration: '17s' },
    { id: 10, size: 7, left: '62%', delay: '4.5s', duration: '11s' },
    { id: 11, size: 11, left: '78%', delay: '1.5s', duration: '19s' },
    { id: 12, size: 5, left: '92%', delay: '5.5s', duration: '8s' },
  ];

  return (
    <div className="relative min-h-screen w-full flex items-center justify-center overflow-hidden bg-olive-950 px-4">
      {/* Animated gradient background */}
      <div className="absolute inset-0 bg-gradient-to-br from-olive-950 via-olive-900 to-olive-950 animate-gradient" />

      {/* Background orbs */}
      <div className="absolute top-1/4 left-1/4 w-72 h-72 md:w-96 md:h-96 bg-olive-accent/8 rounded-full blur-[80px] md:blur-[120px] animate-pulse pointer-events-none" />
      <div 
         className="absolute bottom-1/4 right-1/4 w-72 h-72 md:w-96 md:h-96 bg-olive-glow rounded-full blur-[80px] md:blur-[120px] animate-pulse pointer-events-none" 
        style={{ animationDelay: '2s' }} 
      />

      {/* Floating particles */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none z-0">
        {particles.map((p) => (
          <div
            key={p.id}
            className="absolute rounded-full bg-olive-accent/20 animate-particle-float"
            style={{
              width: `${p.size}px`,
              height: `${p.size}px`,
              left: p.left,
              bottom: '-5%',
              animationDuration: p.duration,
              animationDelay: p.delay,
            }}
          />
        ))}
      </div>

      {/* Main Glassmorphic Login Card */}
      <div className="relative z-10 w-full max-w-md p-8 md:p-10 rounded-2xl glass-dark border border-olive-700/20 shadow-2xl animate-fade-in-scale">
        
        {/* Glow behind the card */}
        <div className="absolute -inset-0.5 bg-gradient-to-r from-olive-accent/10 to-olive-glow blur-xl rounded-2xl -z-10 opacity-70 pointer-events-none" />

        {/* Lock/Security Header Icon */}
        <div className="flex justify-center mb-6">
          <div className="relative flex items-center justify-center w-16 h-16 rounded-2xl bg-olive-900/80 border border-olive-500/20 text-olive-accent shadow-lg shadow-olive-accent/5 animate-float">
            <div className="absolute inset-0 rounded-2xl bg-olive-accent/5 blur-sm" />
            <svg 
              className="w-8 h-8 relative z-10 text-olive-accent-light" 
              fill="none" 
              stroke="currentColor" 
              strokeWidth="2" 
              viewBox="0 0 24 24" 
              xmlns="http://www.w3.org/2000/svg"
            >
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
            </svg>
          </div>
        </div>

        {/* Logo and Titles */}
        <div className="text-center mb-8">
          <h2 className="text-3xl font-extrabold tracking-wide gradient-text mb-2 animate-pulse-slow">
            Knowledge Vault
          </h2>
          <p className="text-xs md:text-sm text-olive-300 font-medium leading-relaxed px-4">
            Authenticate to unlock your local second brain and access customized intelligence.
          </p>
        </div>

        {/* Error Notification */}
        {error && (
          <div className="flex items-start gap-3 p-3.5 mb-6 rounded-xl bg-red-950/30 border border-red-500/20 text-red-200 text-xs animate-fade-in relative">
            <svg className="w-5 h-5 shrink-0 text-red-400" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            <div className="flex-1 pr-6">{error}</div>
            <button 
              id="close-error-btn"
              onClick={() => setLocalError(null)} 
              className="absolute top-3 right-3 text-red-400/75 hover:text-red-200 transition-colors cursor-pointer"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        )}

        {/* Credentials Form */}
        <form onSubmit={handleSubmit} className="space-y-4">
          {isSignUp && (
            <div className="space-y-1.5">
              <label htmlFor="name-input" className="block text-xs font-semibold text-olive-300">
                Full Name
              </label>
              <div className="relative">
                <span className="absolute inset-y-0 left-0 flex items-center pl-3.5 pointer-events-none text-olive-400">
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M15.75 6a3.75 3.75 0 1 1-7.5 0 3.75 3.75 0 0 1 7.5 0ZM4.501 20.118a7.5 7.5 0 0 1 14.998 0A17.933 17.933 0 0 1 12 21.75c-2.676 0-5.216-.584-7.499-1.632Z" />
                  </svg>
                </span>
                <input
                  id="name-input"
                  type="text"
                  placeholder="John Doe"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full pl-10 pr-4 py-3 bg-olive-900/40 border border-olive-750/30 rounded-xl text-sm text-olive-100 placeholder-olive-500 focus:outline-none focus:ring-2 focus:ring-olive-accent/40 focus:border-olive-accent/40 transition-all duration-200"
                  required
                />
              </div>
            </div>
          )}

          <div className="space-y-1.5">
            <label htmlFor="email-input" className="block text-xs font-semibold text-olive-300">
              Email Address
            </label>
            <div className="relative">
              <span className="absolute inset-y-0 left-0 flex items-center pl-3.5 pointer-events-none text-olive-400">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M21.75 6.75v10.5a2.25 2.25 0 0 1-2.25 2.25h-15a2.25 2.25 0 0 1-2.25-2.25V6.75m19.5 0A2.25 2.25 0 0 0 19.5 4.5h-15a2.25 2.25 0 0 0-2.25 2.25m19.5 0v.243a2.25 2.25 0 0 1-1.07 1.916l-7.5 4.615a2.25 2.25 0 0 1-2.36 0L3.32 8.91a2.25 2.25 0 0 1-1.07-1.916V6.75" />
                </svg>
              </span>
              <input
                id="email-input"
                type="email"
                placeholder="name@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full pl-10 pr-4 py-3 bg-olive-900/40 border border-olive-750/30 rounded-xl text-sm text-olive-100 placeholder-olive-500 focus:outline-none focus:ring-2 focus:ring-olive-accent/40 focus:border-olive-accent/40 transition-all duration-200"
                required
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="password-input" className="block text-xs font-semibold text-olive-300">
              Password
            </label>
            <div className="relative">
              <span className="absolute inset-y-0 left-0 flex items-center pl-3.5 pointer-events-none text-olive-400">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M16.5 10.5V6.75a4.5 4.5 0 1 0-9 0v3.75m-.75 11.25h10.5a2.25 2.25 0 0 0 2.25-2.25v-6.75a2.25 2.25 0 0 0-2.25-2.25H6.75a2.25 2.25 0 0 0-2.25 2.25v6.75a2.25 2.25 0 0 0 2.25 2.25z" />
                </svg>
              </span>
              <input
                id="password-input"
                type="password"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full pl-10 pr-4 py-3 bg-olive-900/40 border border-olive-750/30 rounded-xl text-sm text-olive-100 placeholder-olive-500 focus:outline-none focus:ring-2 focus:ring-olive-accent/40 focus:border-olive-accent/40 transition-all duration-200"
                required
              />
            </div>
          </div>

          <button
            id="submit-auth-btn"
            type="submit"
            disabled={loading}
            className="w-full py-3.5 px-4 rounded-xl bg-gradient-to-r from-olive-accent to-olive-accent-dark hover:from-olive-accent-light hover:to-olive-accent text-white font-semibold shadow-lg shadow-olive-accent/15 transition-all duration-300 hover:scale-[1.01] hover:shadow-olive-accent/25 focus:outline-none focus:ring-2 focus:ring-olive-accent/40 cursor-pointer disabled:opacity-50 disabled:pointer-events-none flex items-center justify-center gap-2"
          >
            {isSignUp ? 'Create Account' : 'Sign In'}
          </button>
        </form>

        <div className="mt-4 text-center">
          <button
            id="toggle-mode-btn"
            type="button"
            onClick={() => {
              setIsSignUp(!isSignUp);
              setLocalError(null);
            }}
            className="text-xs text-olive-300 hover:text-olive-accent-light transition-colors cursor-pointer font-medium"
          >
            {isSignUp ? 'Already have an account? Sign In' : "Don't have an account? Create Account"}
          </button>
        </div>

        {authConfig.providers.length > 0 && (
          <div className="mt-6 space-y-4">
            <div className="relative flex py-2 items-center">
              <div className="flex-grow border-t border-olive-800/40"></div>
              <span className="flex-shrink mx-4 text-[10px] text-olive-400 font-bold uppercase tracking-wider">Or continue with</span>
              <div className="flex-grow border-t border-olive-800/40"></div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              {authConfig.providers.includes('google') && (
                <button
                  id="google-login-btn"
                  disabled={loading}
                  onClick={handleGoogleLogin}
                  className="flex items-center justify-center gap-2 py-3 px-4 rounded-xl border border-olive-750/30 bg-olive-900/40 hover:bg-olive-800/60 text-xs font-semibold text-olive-100 transition-all duration-300 hover:scale-[1.02] hover:border-olive-accent/40 cursor-pointer disabled:opacity-50"
                >
                  <svg className="w-4 h-4" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                    <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
                    <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
                    <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z" fill="#FBBC05"/>
                    <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/>
                  </svg>
                  <span>Google</span>
                </button>
              )}

              {authConfig.providers.includes('github') && (
                <button
                  id="github-login-btn"
                  disabled={loading}
                  onClick={handleGithubLogin}
                  className="flex items-center justify-center gap-2 py-3 px-4 rounded-xl border border-olive-750/30 bg-olive-950/60 hover:bg-olive-900/60 text-xs font-semibold text-olive-100 transition-all duration-300 hover:scale-[1.02] hover:border-olive-accent/40 cursor-pointer disabled:opacity-50"
                >
                  <svg className="w-4 h-4 fill-olive-100" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                    <path fillRule="evenodd" clipRule="evenodd" d="M12 2C6.477 2 2 6.477 2 12c0 4.42 2.865 8.166 6.839 9.489.5.092.682-.217.682-.482 0-.237-.008-.866-.013-1.7-2.782.603-3.369-1.34-3.369-1.34-.454-1.156-1.11-1.464-1.11-1.464-.908-.62.069-.608.069-.608 1.003.07 1.531 1.03 1.531 1.03.892 1.529 2.341 1.087 2.91.831.092-.646.35-1.086.636-1.336-2.22-.253-4.555-1.11-4.555-4.943 0-1.091.39-1.984 1.029-2.683-.103-.253-.446-1.27.098-2.647 0 0 .84-.269 2.75 1.025A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.294 2.747-1.025 2.747-1.025.546 1.377.203 2.394.1 2.647.64.699 1.028 1.592 1.028 2.683 0 3.842-2.339 4.687-4.566 4.935.359.309.678.919.678 1.852 0 1.336-.012 2.415-.012 2.743 0 .267.18.579.688.481C19.137 20.162 22 16.418 22 12c0-5.523-4.477-10-10-10z" />
                  </svg>
                  <span>GitHub</span>
                </button>
              )}
            </div>
          </div>
        )}

        {/* Loading overlay overlay */}
        {loading && (
          <div className="absolute inset-0 bg-olive-950/70 backdrop-blur-sm rounded-2xl flex flex-col items-center justify-center z-20 animate-fade-in">
            <div className="relative w-12 h-12 mb-4">
              <div className="absolute inset-0 rounded-full border-4 border-olive-700/50" />
              <div className="absolute inset-0 rounded-full border-4 border-t-olive-accent border-r-transparent border-b-transparent border-l-transparent animate-spin" />
            </div>
            <p className="text-xs text-olive-300 font-semibold animate-pulse">
              Initiating secure connection...
            </p>
          </div>
        )}

        {/* Footer */}
        <div className="mt-8 pt-6 border-t border-olive-750/30 text-center">
          <p className="text-[10px] text-olive-400 flex items-center justify-center gap-1.5 font-medium">
            <svg className="w-3.5 h-3.5 text-olive-accent/70" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
            </svg>
            Private & Secure. Your data stays locally routed.
          </p>
        </div>

      </div>
    </div>
  );
}


