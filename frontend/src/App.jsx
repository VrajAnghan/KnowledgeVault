// frontend/src/App.jsx
import { useState } from 'react';
import Sidebar from './components/Sidebar';
import ChatPanel from './components/ChatPanel';
import UploadPanel from './components/UploadPanel';
import DocumentList from './components/DocumentList';
import SummarizePanel from './components/SummarizePanel';
import ComparePanel from './components/ComparePanel';
import GraphPanel from './components/GraphPanel';
import AnalyticsPanel from './components/AnalyticsPanel';

import SearchPanel from './components/SearchPanel';
import SessionSidebar from './components/SessionSidebar';

import LoginPage from './components/LoginPage';
import UserMenu from './components/UserMenu';
import { AuthProvider, useAuth } from './contexts/AuthContext';

const pages = {
  Home: ChatPanel,
  Search: SearchPanel,
  Upload: UploadPanel,
  Documents: DocumentList,
  Summarize: SummarizePanel,
  Compare: ComparePanel,
  Graph: GraphPanel,
  Analytics: AnalyticsPanel,
};

function AppContent() {
  const { user, loading } = useAuth();
  const [currentPage, setCurrentPage] = useState('Home');
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [currentSessionId, setCurrentSessionId] = useState(null);

  const PageComponent = pages[currentPage] || ChatPanel;

  if (loading) {
    return (
      <div className="min-h-screen w-full flex flex-col items-center justify-center bg-olive-950 relative overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-br from-olive-950 via-olive-900 to-olive-950 animate-gradient" />
        <div className="relative z-10 flex flex-col items-center justify-center">
          <div className="relative w-16 h-16 mb-4">
            <div className="absolute inset-0 rounded-full border-4 border-olive-750/30" />
            <div className="absolute inset-0 rounded-full border-4 border-t-olive-accent border-r-transparent border-b-transparent border-l-transparent animate-spin" />
          </div>
          <h3 className="text-sm font-semibold text-olive-300 animate-pulse tracking-wide">
            Opening Knowledge Vault...
          </h3>
        </div>
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  return (
    <div className="flex h-screen overflow-hidden bg-olive-950">
      {/* Ambient background glow */}
      <div
        className="fixed inset-0 pointer-events-none z-0"
        style={{
          background: 'radial-gradient(ellipse 60% 50% at 20% 50%, rgba(107,142,35,0.04) 0%, transparent 70%), radial-gradient(ellipse 40% 40% at 80% 20%, rgba(107,142,35,0.03) 0%, transparent 60%)',
        }}
      />

      {/* Sidebar (Fixed) */}
      <Sidebar
        currentPage={currentPage}
        onNavigate={setCurrentPage}
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed(!sidebarCollapsed)}
      />

      {/* Content Area (Pushed by fixed sidebar) */}
      <div 
        className="flex flex-1 h-screen overflow-hidden transition-all duration-300"
        style={{ marginLeft: sidebarCollapsed ? 72 : 260 }}
      >
        {/* Session History Sidebar — Only on Chat page */}
        {currentPage === 'Home' && (
          <SessionSidebar 
            currentSessionId={currentSessionId}
            onSelectSession={setCurrentSessionId}
            onNewChat={() => setCurrentSessionId(null)}
          />
        )}

        {/* Main content */}
        <main className="flex-1 flex flex-col h-screen overflow-hidden relative z-10">
          {/* Top bar */}
          <header className="glass-dark flex items-center justify-between px-8 py-3.5 shrink-0 z-20">
            <div className="flex items-center gap-3">
              <h1 className="text-lg font-bold gradient-text tracking-wide">
                Knowledge Vault
              </h1>
              <span className="text-olive-500 text-xs">•</span>
              <span className="text-xs text-olive-400 font-medium">{currentPage}</span>
            </div>
            <div className="flex items-center gap-3">
              <UserMenu />
            </div>
          </header>

          {/* Page content — scrollable */}
          <div className="flex-1 overflow-y-auto bg-dots">
            <PageComponent 
              sessionId={currentSessionId} 
              onSessionChange={setCurrentSessionId} 
            />
          </div>
        </main>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}
