"use client";
import React, { useEffect, useMemo, useState } from 'react';
import { CheckCircle2, Clock, XCircle, Server, RefreshCw, Activity, Layers3, Workflow, Plus, X } from 'lucide-react';
import { getToken } from '@/lib/auth';

const getApiBase = () => {
  if (typeof window !== 'undefined') {
    return `${window.location.protocol}//${window.location.hostname}:8000`;
  }
  return process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
};
const API_BASE = getApiBase();

type Queue = { id: string; name: string; priority: number; concurrency_limit: number; is_paused: boolean; description?: string | null; };
type Job = { id: string; queue_id: string; status: string; payload: Record<string, unknown>; run_at?: string | null; created_at: string; updated_at: string; };
type Worker = { id: string; name: string; last_heartbeat: string; is_active: boolean; };
type Metrics = { projects: number; queues: number; active_workers: number; queued_jobs: number; running_jobs: number; completed_jobs: number; failed_jobs: number; dlq_jobs: number; };
type QueueHealth = { queue: Queue; stats: { queued: number; running: number; completed: number; failed: number; dlq: number; }; };

export default function Dashboard() {
  const [queues, setQueues] = useState<Queue[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [workers, setWorkers] = useState<Worker[]>([]);
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [health, setHealth] = useState<Record<string, QueueHealth>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  // Modal State
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [deployQueueId, setDeployQueueId] = useState('');
  const [taskType, setTaskType] = useState('process_video');
  const [taskName, setTaskName] = useState('');
  const [taskParams, setTaskParams] = useState<Record<string, string>>({
    file_id: '12345',
    priority: 'normal',
  });
  const [deployLoading, setDeployLoading] = useState(false);
  const [deployError, setDeployError] = useState<string | null>(null);

  const loadData = async (isSilent = false) => {
    try {
      if (!isSilent) setLoading(true);
      setError(null);
      
      const token = getToken();
      if (!token) {
        window.location.href = '/login';
        return;
      }

      const headers = { Authorization: `Bearer ${token}` };

      let projectRes: Response | null = null;
      let metricsRes: Response | null = null;
      let workersRes: Response | null = null;
      
      try {
        [projectRes, metricsRes, workersRes] = await Promise.all([
          fetch(`${API_BASE}/api/projects/`, { headers }),
          fetch(`${API_BASE}/api/metrics`, { headers }).catch(() => null),
          fetch(`${API_BASE}/api/workers`, { headers }).catch(() => null),
        ]);
      } catch (err) {
        throw new Error('Failed to fetch platform data');
      }

      if (!projectRes) throw new Error('Projects endpoint unavailable');
      if (projectRes.status === 401) {
        localStorage.removeItem('auth_token');
        window.location.href = '/login';
        return;
      }

      let projects = await projectRes.json();
      if (!Array.isArray(projects) || projects.length === 0) {
        try {
          const createProjectRes = await fetch(`${API_BASE}/api/projects/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', ...headers },
            body: JSON.stringify({ name: 'My First Project' }),
          });
          projects = [await createProjectRes.json()];
        } catch (err) {
          throw new Error('Failed to create project');
        }
      }

      const projectId = Array.isArray(projects) ? projects[0].id : projects.id;
      
      let queueList: Queue[] = [];
      try {
        const queueRes = await fetch(`${API_BASE}/api/projects/${projectId}/queues/`, { headers });
        const queueData = await queueRes.json();
        queueList = Array.isArray(queueData) ? queueData : [];
      } catch (err) {
        console.warn('Failed to load queues:', err);
      }
      
      setQueues(queueList);
      
      if (queueList.length > 0 && !deployQueueId) {
        setDeployQueueId(queueList[0].id);
      }

      const metricsData = metricsRes && metricsRes.ok ? await metricsRes.json().catch(() => null) : null;
      const workersData = workersRes && workersRes.ok ? await workersRes.json().catch(() => []) : [];
      setMetrics(metricsData);
      setWorkers(Array.isArray(workersData) ? workersData : []);

      const jobsByQueue = await Promise.all(queueList.map(async (queue) => {
        try {
          const res = await fetch(`${API_BASE}/api/queues/${queue.id}/jobs/`, { headers });
          if (!res.ok) {
            console.warn(`Jobs fetch failed for queue ${queue.id}: ${res.status}`);
            return [];
          }
          const data = await res.json();
          return Array.isArray(data) ? data : [];
        } catch (err) {
          console.warn(`Jobs fetch error for queue ${queue.id}:`, err);
          return [];
        }
      }));
      const allJobs = jobsByQueue.flat() as Job[];
      setJobs(allJobs.sort((a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime()));

      const healthEntries = await Promise.all(queueList.map(async (queue) => {
        try {
          const res = await fetch(`${API_BASE}/api/projects/${projectId}/queues/${queue.id}/health`, { headers });
          if (!res.ok) {
            console.warn(`Health fetch failed for queue ${queue.id}: ${res.status}`);
            return [queue.id, { queue, stats: { queued: 0, running: 0, completed: 0, failed: 0, dlq: 0 } }] as const;
          }
          return [queue.id, await res.json()] as const;
        } catch (err) {
          console.warn(`Health fetch error for queue ${queue.id}:`, err);
          return [queue.id, { queue, stats: { queued: 0, running: 0, completed: 0, failed: 0, dlq: 0 } }] as const;
        }
      }));
      setHealth(Object.fromEntries(healthEntries));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load dashboard data');
    } finally {
      if (!isSilent) setLoading(false);
    }
  };

  useEffect(() => { 
    void loadData(); 
    const interval = setInterval(() => { void loadData(true); }, 2500);
    return () => clearInterval(interval);
  }, []);

  const handleDeploy = async (e: React.FormEvent) => {
    e.preventDefault();
    setDeployLoading(true);
    setDeployError(null);
    try {
      const payload = {
        task: taskType,
        task_name: taskName,
        ...taskParams,
      };

      const token = getToken();
      const res = await fetch(`${API_BASE}/api/queues/${deployQueueId}/jobs/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ payload }),
      });
      if (!res.ok) throw new Error('Failed to deploy job');
      setIsModalOpen(false);
      setTaskName('');
      setTaskParams({ file_id: '12345', priority: 'normal' });
      void loadData(true);
    } catch (err) {
      setDeployError(err instanceof Error ? err.message : 'An error occurred');
    } finally {
      setDeployLoading(false);
    }
  };

  const handleCreateDemoQueue = async () => {
    const token = getToken();
    const projectRes = await fetch(`${API_BASE}/api/projects/`, { headers: { Authorization: `Bearer ${token}` } });
    const projects = await projectRes.json();
    if (projects && projects.length > 0) {
      await fetch(`${API_BASE}/api/projects/${projects[0].id}/queues/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ name: 'default_queue', priority: 1, concurrency_limit: 10 }),
      });
      void loadData(true);
    }
  };

  const stats = useMemo(() => ({
    activeWorkers: metrics?.active_workers ?? workers.filter((w) => w.is_active).length,
    queuedJobs: metrics?.queued_jobs ?? jobs.filter((j) => j.status === 'queued').length,
    completedToday: metrics?.completed_jobs ?? jobs.filter((j) => j.status === 'completed').length,
    failedToday: metrics?.failed_jobs ?? jobs.filter((j) => j.status === 'failed' || j.status === 'dlq').length,
  }), [metrics, workers, jobs]);

  return (
    <>
      <div className="flex justify-end mb-4 gap-4">
        {queues.length === 0 && !loading && (
          <button onClick={handleCreateDemoQueue} className="premium-button-secondary">
            Create Default Queue
          </button>
        )}
        <button onClick={() => setIsModalOpen(true)} className="premium-button flex items-center gap-2">
          <Plus className="w-4 h-4" /> Deploy Job
        </button>
      </div>

      <div className="space-y-8 pb-20">
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
          <StatCard icon={<Server className="w-5 h-5 text-blue-400" />} label="Active Workers" value={stats.activeWorkers} glowColor="rgba(96, 165, 250, 0.4)" />
          <StatCard icon={<Clock className="w-5 h-5 text-purple-400" />} label="Queued Jobs" value={stats.queuedJobs} glowColor="rgba(192, 132, 252, 0.4)" />
          <StatCard icon={<CheckCircle2 className="w-5 h-5 text-emerald-400" />} label="Completed" value={stats.completedToday} glowColor="rgba(52, 211, 153, 0.4)" />
          <StatCard icon={<XCircle className="w-5 h-5 text-rose-400" />} label="Failed" value={stats.failedToday} glowColor="rgba(2fb, 113, 133, 0.4)" />
        </div>

        <div className="grid grid-cols-1 xl:grid-cols-3 gap-8">
          <div className="xl:col-span-2 premium-panel p-8">
            <div className="flex justify-between items-center mb-6 border-b border-white/10 pb-4">
              <h2 className="text-2xl font-bold tracking-tight text-white flex items-center gap-3">
                <Activity className="w-6 h-6 text-blue-400" /> Queue Health
              </h2>
              <div className="flex items-center gap-3">
                <span className="flex items-center gap-1.5 text-xs text-emerald-400 bg-emerald-500/10 px-2 py-1 rounded-full border border-emerald-500/20">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse"></span> Live Sync
                </span>
                <button className="text-zinc-400 hover:text-white transition-colors p-2 hover:bg-white/5 rounded-full" onClick={() => void loadData()}>
                  <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin text-blue-400' : ''}`} />
                </button>
              </div>
            </div>
            <div className="grid gap-4 md:grid-cols-2">
              {loading && queues.length === 0 && <p className="text-sm text-zinc-400 animate-pulse">Synchronizing platform data…</p>}
              {!loading && queues.length === 0 && !error && <p className="text-sm text-zinc-500">No queues found. Click "Create Default Queue" to start.</p>}
              {!loading && error && <p className="text-sm text-rose-400 bg-rose-500/10 p-4 rounded-xl border border-rose-500/20">{error}</p>}
              {queues.map((queue) => (
                <QueueHealthCard key={queue.id} queue={queue} health={health[queue.id]} />
              ))}
            </div>
          </div>

          <div className="premium-panel p-8">
            <div className="flex items-center gap-3 mb-6 border-b border-white/10 pb-4">
              <Server className="w-6 h-6 text-purple-400" />
              <h2 className="text-2xl font-bold tracking-tight text-white">Cluster Nodes</h2>
            </div>
            <div className="space-y-3">
              {workers.length === 0 && !loading && <p className="text-sm text-zinc-500">No active workers found. Run the python worker script to start processing jobs.</p>}
              {workers.map((worker) => (
                <WorkerCard key={worker.id} worker={worker} />
              ))}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 xl:grid-cols-3 gap-8">
          <div className="xl:col-span-2 premium-panel p-8">
            <div className="flex justify-between items-center mb-6 border-b border-white/10 pb-4">
              <h2 className="text-2xl font-bold tracking-tight text-white flex items-center gap-3">
                <Layers3 className="w-6 h-6 text-emerald-400" /> Execution Log
              </h2>
              <div className="flex items-center gap-2 text-sm text-zinc-400 bg-white/5 px-3 py-1 rounded-full border border-white/10">
                {jobs.length} total tasks
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="text-[11px] text-zinc-500 uppercase tracking-wider font-semibold border-b border-white/10">
                  <tr>
                    <th className="px-4 py-3">Task ID</th>
                    <th className="px-4 py-3">Queue</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Updated</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {jobs.length === 0 && !loading && (
                    <tr><td colSpan={4} className="px-4 py-8 text-center text-zinc-500">No jobs recorded yet. Deploy a job to see it here.</td></tr>
                  )}
                  {jobs.slice(0, 10).map((job) => (
                    <JobRow key={job.id} id={job.id.slice(0, 8)} queue={queues.find((q) => q.id === job.queue_id)?.name || 'queue'} status={job.status} time={new Date(job.updated_at).toLocaleString()} />
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="premium-panel p-8">
            <div className="flex items-center gap-3 mb-6 border-b border-white/10 pb-4">
              <Workflow className="w-6 h-6 text-rose-400" />
              <h2 className="text-2xl font-bold tracking-tight text-white">System Metrics</h2>
            </div>
            <div className="space-y-4 text-sm text-zinc-300">
              <MetricRow label="Total Projects" value={metrics?.projects ?? queues.length > 0 ? 1 : 0} />
              <MetricRow label="Active Queues" value={metrics?.queues ?? queues.length} />
              <MetricRow label="Currently Running" value={metrics?.running_jobs ?? jobs.filter((j) => j.status === 'running').length} />
              <MetricRow label="Dead Letter Queue" value={metrics?.dlq_jobs ?? jobs.filter((j) => j.status === 'dlq').length} />
            </div>
          </div>
        </div>
      </div>

      {isModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm">
          <div className="premium-panel w-full max-w-2xl p-8 relative">
            <button onClick={() => setIsModalOpen(false)} className="absolute top-6 right-6 text-zinc-400 hover:text-white p-2">
              <X className="w-5 h-5" />
            </button>
            <h3 className="text-3xl font-bold text-white mb-2">Deploy New Job</h3>
            <p className="text-zinc-400 text-sm mb-6">Configure and submit a new job to your queue</p>
            
            {deployError && <div className="mb-6 p-4 bg-rose-500/10 border border-rose-500/20 rounded-xl text-rose-400 text-sm">{deployError}</div>}
            
            <form onSubmit={handleDeploy} className="space-y-6">
              <div className="grid grid-cols-2 gap-6">
                <div>
                  <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-3">Target Queue</label>
                  <select 
                    value={deployQueueId} 
                    onChange={(e) => setDeployQueueId(e.target.value)}
                    className="w-full bg-white/5 border border-white/10 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 transition-all"
                    required
                  >
                    {queues.length === 0 && <option value="">No queues available</option>}
                    {queues.map((q) => <option key={q.id} value={q.id} className="bg-[#09090b]">{q.name}</option>)}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-3">Job Name</label>
                  <input 
                    type="text"
                    value={taskName}
                    onChange={(e) => setTaskName(e.target.value)}
                    placeholder="e.g., Video Processing #123"
                    className="w-full bg-white/5 border border-white/10 rounded-lg px-4 py-3 text-white placeholder-zinc-500 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 transition-all"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-3">Task Type</label>
                <select 
                  value={taskType}
                  onChange={(e) => setTaskType(e.target.value)}
                  className="w-full bg-white/5 border border-white/10 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 transition-all"
                >
                  <option value="process_video">Process Video</option>
                  <option value="generate_thumbnail">Generate Thumbnail</option>
                  <option value="extract_audio">Extract Audio</option>
                  <option value="transcribe">Transcribe Audio</option>
                  <option value="send_email">Send Email</option>
                  <option value="backup_data">Backup Data</option>
                </select>
              </div>

              <div className="border-t border-white/10 pt-6">
                <h4 className="text-sm font-semibold text-white mb-4">Job Parameters</h4>
                <div className="space-y-4">
                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-2">File ID</label>
                    <input 
                      type="text"
                      value={taskParams.file_id || ''}
                      onChange={(e) => setTaskParams({ ...taskParams, file_id: e.target.value })}
                      placeholder="12345"
                      className="w-full bg-white/5 border border-white/10 rounded-lg px-4 py-2 text-white placeholder-zinc-500 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 transition-all text-sm"
                    />
                    <p className="text-xs text-zinc-500 mt-1">The resource ID to process</p>
                  </div>

                  <div>
                    <label className="block text-xs font-semibold text-zinc-400 uppercase tracking-wider mb-2">Priority</label>
                    <select 
                      value={taskParams.priority || 'normal'}
                      onChange={(e) => setTaskParams({ ...taskParams, priority: e.target.value })}
                      className="w-full bg-white/5 border border-white/10 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500 transition-all text-sm"
                    >
                      <option value="low">Low</option>
                      <option value="normal">Normal</option>
                      <option value="high">High</option>
                      <option value="critical">Critical</option>
                    </select>
                  </div>
                </div>
              </div>
              
              <div className="flex gap-3 pt-4">
                <button 
                  type="button"
                  onClick={() => setIsModalOpen(false)}
                  className="flex-1 px-4 py-3 rounded-lg border border-white/10 text-white font-medium hover:bg-white/5 transition-colors"
                >
                  Cancel
                </button>
                <button 
                  type="submit" 
                  disabled={deployLoading || queues.length === 0} 
                  className="flex-1 premium-button px-4 py-3 font-medium"
                >
                  {deployLoading ? 'Deploying...' : 'Deploy Job'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  );
}

function StatCard({ icon, label, value, glowColor }: { icon: React.ReactNode; label: string; value: number; glowColor: string }) {
  return (
    <div className="premium-card p-6 flex flex-col gap-4 group" style={{"--color-accent-glow": glowColor} as React.CSSProperties}>
      <div className="p-3 bg-white/5 border border-white/10 rounded-xl w-fit group-hover:scale-110 transition-transform duration-300">{icon}</div>
      <div>
        <p className="text-[12px] text-zinc-400 font-bold uppercase tracking-widest">{label}</p>
        <p className="text-4xl font-extrabold mt-2 tracking-tight text-white">{value.toLocaleString()}</p>
      </div>
    </div>
  );
}

function QueueHealthCard({ queue, health }: { queue: Queue; health?: QueueHealth }) {
  return (
    <div className="premium-card p-5 group">
      <div className="flex items-center justify-between mb-4">
        <div>
          <p className="font-bold text-white text-lg">{queue.name}</p>
          <p className="text-xs text-zinc-400 mt-1">Priority {queue.priority} • {queue.concurrency_limit} concurrency</p>
        </div>
        <span className={`status-badge ${queue.is_paused ? 'bg-orange-500/20 text-orange-400 border-orange-500/30' : 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30 shadow-[0_0_10px_rgba(16,185,129,0.2)]'}`}>
          {queue.is_paused ? 'Paused' : 'Active'}
        </span>
      </div>
      <div className="grid grid-cols-2 gap-3 text-sm">
        <div className="rounded-xl bg-white/5 border border-white/5 p-3 flex justify-between items-center group-hover:bg-white/10 transition-colors">
          <p className="text-zinc-400 text-xs font-medium uppercase tracking-wider">Queued</p>
          <p className="font-bold text-white">{health?.stats.queued ?? 0}</p>
        </div>
        <div className="rounded-xl bg-white/5 border border-white/5 p-3 flex justify-between items-center group-hover:bg-white/10 transition-colors">
          <p className="text-zinc-400 text-xs font-medium uppercase tracking-wider">Running</p>
          <p className="font-bold text-blue-400">{health?.stats.running ?? 0}</p>
        </div>
      </div>
    </div>
  );
}

function WorkerCard({ worker }: { worker: Worker }) {
  return (
    <div className="rounded-xl border border-white/10 bg-white/5 p-4 flex items-center justify-between hover:bg-white/10 transition-colors">
      <div>
        <p className="font-bold text-white flex items-center gap-2">
          {worker.name}
        </p>
        <p className="text-[11px] text-zinc-500 mt-1 font-mono">{new Date(worker.last_heartbeat).toLocaleString()}</p>
      </div>
      <span className={`status-badge ${worker.is_active ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30' : 'bg-rose-500/20 text-rose-400 border-rose-500/30'}`}>
        {worker.is_active ? 'Online' : 'Offline'}
      </span>
    </div>
  );
}

function MetricRow({ label, value }: { label: string; value: number }) {
  return (
    <div className="flex items-center justify-between rounded-xl bg-white/5 border border-white/5 px-4 py-3">
      <span className="text-zinc-400 font-medium">{label}</span>
      <span className="font-bold text-white bg-white/10 px-2 py-0.5 rounded-md">{value}</span>
    </div>
  );
}

function JobRow({ id, queue, status, time }: { id: string; queue: string; status: string; time: string }) {
  const statusColors: Record<string, string> = {
    running: 'bg-blue-500/20 text-blue-400 border border-blue-500/30 animate-pulse',
    queued: 'bg-zinc-500/20 text-zinc-400 border border-zinc-500/30',
    scheduled: 'bg-orange-500/20 text-orange-400 border border-orange-500/30',
    completed: 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30',
    failed: 'bg-rose-500/20 text-rose-400 border border-rose-500/30',
    dlq: 'bg-purple-500/20 text-purple-400 border border-purple-500/30',
  };

  return (
    <tr className="hover:bg-white/[0.04] transition-colors">
      <td className="px-4 py-4 font-mono text-[13px] text-zinc-400">{id}</td>
      <td className="px-4 py-4 text-white font-medium text-[14px]">{queue}</td>
      <td className="px-4 py-4">
        <span className={`status-badge ${statusColors[status] || 'bg-white/10 text-zinc-400'}`}>{status}</span>
      </td>
      <td className="px-4 py-4 text-zinc-500 text-[12px] font-mono">{time}</td>
    </tr>
  );
}
