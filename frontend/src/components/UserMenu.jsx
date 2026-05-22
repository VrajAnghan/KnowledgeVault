// frontend/src/components/UserMenu.jsx
import { useState, useRef, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';

export default function UserMenu() {
  const { user, logout } = useAuth();
  const [isOpen, setIsOpen] = useState(false);
  const menuRef = useRef(null);

  useEffect(() => {
    function handleClickOutside(event) {
      if (menuRef.current && !menuRef.current.contains(event.target)) {
        setIsOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  if (!user) return null;

  const initials = user.name
    ? user.name.split(' ').map(n => n[0]).join('').slice(0, 2).toUpperCase()
    : user.email ? user.email.slice(0, 2).toUpperCase() : 'U';

  const providerLabel = user.provider 
    ? user.provider.charAt(0).toUpperCase() + user.provider.slice(1) 
    : null;

  return (
    <div className="relative" ref={menuRef}>
      {/* Menu Trigger */}
      <button
        id="user-menu-btn"
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2.5 pl-1.5 pr-3.5 py-1.5 rounded-full glass hover:bg-olive-800/40 border border-olive-700/20 hover:border-olive-accent/40 transition-all duration-350 hover:scale-[1.02] cursor-pointer focus:outline-none focus:ring-1.5 focus:ring-olive-accent/30"
      >
        {user.avatar_url ? (
          <img
            src={user.avatar_url}
            alt={user.name || 'User avatar'}
            className="w-7 h-7 rounded-full object-cover border border-olive-500/30"
            onError={(e) => {
              e.target.onerror = null;
              e.target.style.display = 'none';
              e.target.nextSibling.style.display = 'flex';
            }}
          />
        ) : null}
        <div
          className="w-7 h-7 rounded-full bg-gradient-to-br from-olive-600 to-olive-accent text-white font-semibold text-xs items-center justify-center border border-olive-500/30"
          style={{ display: user.avatar_url ? 'none' : 'flex' }}
        >
          {initials}
        </div>
        <span className="text-xs font-semibold text-olive-200 tracking-wide max-w-[100px] truncate">
          {user.name || user.email.split('@')[0]}
        </span>
        <svg
          className={`w-3.5 h-3.5 text-olive-400 transition-transform duration-300 ${isOpen ? 'rotate-180' : ''}`}
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          viewBox="0 0 24 24"
        >
          <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {/* Dropdown Menu */}
      {isOpen && (
        <div 
          className="absolute right-0 mt-2.5 w-64 rounded-xl glass-dark border border-olive-700/35 shadow-[0_10px_30px_rgba(0,0,0,0.5)] p-4 animate-fade-in-scale z-50"
          style={{ transformOrigin: 'top right' }}
        >
          {/* User Details */}
          <div className="flex items-center gap-3 pb-3 mb-3 border-b border-olive-750/30">
            <div className="w-10 h-10 rounded-full bg-gradient-to-br from-olive-600 to-olive-accent text-white font-bold text-sm flex items-center justify-center border border-olive-500/20 shadow-inner">
              {user.avatar_url ? (
                <img
                  src={user.avatar_url}
                  alt={user.name || 'User avatar'}
                  className="w-10 h-10 rounded-full object-cover"
                  onError={(e) => { e.target.style.display = 'none'; }}
                />
              ) : initials}
            </div>
            <div className="flex-1 min-w-0">
              <h4 className="text-xs font-bold text-olive-100 truncate">
                {user.name || 'Knowledge User'}
              </h4>
              <p className="text-[10px] text-olive-400 truncate mt-0.5">
                {user.email}
              </p>
            </div>
          </div>

          {/* Additional Info / Provider Badge */}
          {providerLabel && (
            <div className="mb-3 px-2 py-1 bg-olive-900/40 rounded-md border border-olive-850 flex items-center justify-between">
              <span className="text-[10px] text-olive-400 font-medium">Logged in via</span>
              <span className="inline-flex items-center gap-1 text-[9px] font-bold text-olive-200 bg-olive-750/50 rounded px-1.5 py-0.5 border border-olive-700/30">
                {user.provider === 'google' && (
                  <svg className="w-2.5 h-2.5" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                    <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
                    <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
                    <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z" fill="#FBBC05"/>
                    <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/>
                  </svg>
                )}
                {user.provider === 'github' && (
                  <svg className="w-2.5 h-2.5 fill-olive-200" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
                    <path fillRule="evenodd" clipRule="evenodd" d="M12 2C6.477 2 2 6.477 2 12c0 4.42 2.865 8.166 6.839 9.489.5.092.682-.217.682-.482 0-.237-.008-.866-.013-1.7-2.782.603-3.369-1.34-3.369-1.34-.454-1.156-1.11-1.464-1.11-1.464-.908-.62.069-.608.069-.608 1.003.07 1.531 1.03 1.531 1.03.892 1.529 2.341 1.087 2.91.831.092-.646.35-1.086.636-1.336-2.22-.253-4.555-1.11-4.555-4.943 0-1.091.39-1.984 1.029-2.683-.103-.253-.446-1.27.098-2.647 0 0 .84-.269 2.75 1.025A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.294 2.747-1.025 2.747-1.025.546 1.377.203 2.394.1 2.647.64.699 1.028 1.592 1.028 2.683 0 3.842-2.339 4.687-4.566 4.935.359.309.678.919.678 1.852 0 1.336-.012 2.415-.012 2.743 0 .267.18.579.688.481C19.137 20.162 22 16.418 22 12c0-5.523-4.477-10-10-10z" />
                  </svg>
                )}
                {providerLabel}
              </span>
            </div>
          )}

          {/* Action Button */}
          <button
            id="logout-btn"
            onClick={logout}
            className="flex items-center justify-center gap-2 w-full py-2 px-3 rounded-lg text-xs font-semibold bg-red-950/20 hover:bg-red-900/30 text-red-200 border border-red-500/10 hover:border-red-500/30 transition-all duration-200 cursor-pointer focus:outline-none"
          >
            <svg
              className="w-4 h-4"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              viewBox="0 0 24 24"
              xmlns="http://www.w3.org/2000/svg"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"
              />
            </svg>
            <span>Log Out</span>
          </button>
        </div>
      )}
    </div>
  );
}
