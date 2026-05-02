// frontend/src/components/Sidebar.jsx

const navItems = [
  { id: 'Home',      icon: '💬', label: 'Chat',       desc: 'Ask your vault' },
  { id: 'Search',    icon: '⚡', label: 'Search',     desc: 'Hybrid search' },
  { id: 'Upload',    icon: '📤', label: 'Upload',     desc: 'Add documents' },
  { id: 'Documents', icon: '📚', label: 'Documents',  desc: 'Manage files' },
  { id: 'Summarize', icon: '✨', label: 'Summarize',  desc: 'AI summaries' },
  { id: 'Compare',   icon: '⚖️', label: 'Compare',    desc: 'Diff documents' },
  { id: 'Graph',     icon: '🧬', label: 'Graph',      desc: 'Entity map' },
  { id: 'Analytics', icon: '📊', label: 'Analytics',  desc: 'Usage stats' },
];

export default function Sidebar({ currentPage, onNavigate, collapsed, onToggleCollapse }) {
  return (
    <aside
      className={`fixed left-0 top-0 h-screen flex flex-col z-50 transition-all duration-300 ease-in-out ${
        collapsed ? 'w-[72px]' : 'w-[260px]'
      }`}
      style={{
        background: 'linear-gradient(180deg, rgba(15,26,15,0.95) 0%, rgba(8,13,8,0.98) 100%)',
        borderRight: '1px solid rgba(107,142,35,0.1)',
      }}
    >
      {/* Brand */}
      <div className="flex items-center gap-3 px-4 pt-5 pb-5">
        <div
          className="w-10 h-10 rounded-xl flex items-center justify-center text-lg shrink-0 animate-glow"
          style={{
            background: 'linear-gradient(135deg, #6B8E23, #556B2F)',
            boxShadow: '0 4px 15px rgba(107,142,35,0.25)',
          }}
        >
          🌿
        </div>
        {!collapsed && (
          <div className="animate-fade-in">
            <span className="text-[15px] font-bold gradient-text whitespace-nowrap">
              Knowledge Vault
            </span>
            <p className="text-[10px] text-olive-500 mt-0.5">Your Second Brain</p>
          </div>
        )}
      </div>

      {/* Divider */}
      <div className="mx-4 mb-3 border-t border-olive-800" />

      {/* Navigation */}
      <nav className="flex-1 px-2.5 flex flex-col gap-0.5 overflow-y-auto">
        {navItems.map((item, i) => {
          const active = currentPage === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onNavigate(item.id)}
              className={`group w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm transition-all duration-200 cursor-pointer border-none relative
                ${collapsed ? 'justify-center' : ''}
                ${active
                  ? 'text-white'
                  : 'text-olive-400 hover:text-olive-100'
                }
              `}
              style={active ? {
                background: 'linear-gradient(135deg, rgba(107,142,35,0.2), rgba(85,107,47,0.1))',
                boxShadow: '0 2px 12px rgba(107,142,35,0.1)',
              } : {
                background: 'transparent',
              }}
              title={collapsed ? item.label : ''}
            >
              {/* Active indicator */}
              {active && (
                <div
                  className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-5 rounded-r-full"
                  style={{ background: 'linear-gradient(180deg, #8DB436, #6B8E23)' }}
                />
              )}

              <span className={`text-lg shrink-0 transition-transform duration-200 ${active ? 'scale-110' : 'group-hover:scale-110'}`}>
                {item.icon}
              </span>
              {!collapsed && (
                <div className="flex flex-col items-start">
                  <span className={`whitespace-nowrap leading-tight ${active ? 'font-semibold' : 'font-medium'}`}>
                    {item.label}
                  </span>
                  <span className="text-[10px] text-olive-500 whitespace-nowrap">{item.desc}</span>
                </div>
              )}
            </button>
          );
        })}
      </nav>

      {/* Bottom section */}
      <div className="px-2.5 pb-4">
        <div className="mx-1.5 mb-3 border-t border-olive-800" />
        <button
          onClick={onToggleCollapse}
          className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm text-olive-500 hover:text-olive-200 transition-all cursor-pointer border-none bg-transparent
            ${collapsed ? 'justify-center' : ''}`}
          title={collapsed ? 'Expand' : 'Collapse'}
        >
          <span className={`text-base shrink-0 transition-transform duration-300 ${collapsed ? 'rotate-180' : ''}`}>
            ◁
          </span>
          {!collapsed && <span className="text-xs">Collapse</span>}
        </button>
      </div>
    </aside>
  );
}
