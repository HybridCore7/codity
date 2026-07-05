import Dashboard from '@/components/Dashboard'

export const metadata = {
  title: 'JobFlow Platform',
  description: 'Manage and monitor distributed background jobs',
}

export default function Home() {
  return (
    <main className="min-h-screen relative overflow-hidden">
      {/* Background glowing mesh */}
      <div className="bg-glow"></div>
      
      {/* Sleek top navigation */}
      <nav className="sticky top-0 z-50 w-full bg-black/40 backdrop-blur-xl border-b border-white/10 px-6 py-4 flex justify-between items-center">
        <div className="font-bold text-xl tracking-tight text-white flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center shadow-lg shadow-blue-500/30">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" className="text-white"><path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>
          </div>
          JobFlow
        </div>
        <div className="flex gap-4">
          <a href="https://github.com/kunal/jobflow" target="_blank" className="premium-button-secondary flex items-center gap-2">
            View on GitHub
          </a>
        </div>
      </nav>

      <div className="max-w-7xl mx-auto px-4 md:px-8 py-16 space-y-16 relative z-10">
        <header className="text-center space-y-6 pt-10 pb-8">
          <div className="inline-block rounded-full bg-white/5 border border-white/10 px-4 py-1.5 mb-4 backdrop-blur-md">
            <span className="text-xs font-semibold uppercase tracking-wider text-blue-400">v2.0 Architecture</span>
          </div>
          <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight text-white">
            Scale your <span className="text-gradient-accent">workflows.</span><br/>With absolute precision.
          </h1>
          <p className="text-xl text-zinc-400 max-w-2xl mx-auto font-medium tracking-tight">
            Monitor queues, scale distributed workers, and orchestrate complex tasks with unprecedented simplicity and reliability.
          </p>
        </header>

        <Dashboard />
      </div>
    </main>
  )
}
