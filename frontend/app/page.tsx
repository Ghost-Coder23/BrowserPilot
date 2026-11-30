"use client";

import { useEffect, useRef, useState } from "react";
import {
  Activity, ArrowDownRight, ArrowUpRight, Bell, Bot, Boxes, BriefcaseBusiness,
  ChevronDown, CircleHelp, Clock3, Command, CreditCard, FileCheck2, FlaskConical,
  FolderKanban, Gauge, GitBranch, LayoutDashboard, LifeBuoy, LockKeyhole,
  MoreHorizontal, Plus, Radio, Search, Settings2, ShieldCheck, Sparkles,
  TerminalSquare, Users, Workflow, Zap, Play, CheckCircle2, XCircle, Menu
} from "lucide-react";

const nav = [
  { label: "Workspace", items: [
    { name: "Overview", icon: LayoutDashboard },
    { name: "Projects", icon: FolderKanban },
    { name: "Test library", icon: FlaskConical },
    { name: "AI assistant", icon: Bot },
    { name: "Test suites", icon: Boxes },
  ]},
  { label: "Operations", items: [
    { name: "Executions", icon: Activity, count: "3" },
    { name: "Live sessions", icon: Radio },
    { name: "Schedules", icon: Clock3 },
    { name: "Reports", icon: FileCheck2 },
  ]},
  { label: "Platform", items: [
    { name: "AI configuration", icon: Bot },
    { name: "Agents & workers", icon: Workflow },
    { name: "Team & access", icon: Users },
    { name: "Settings", icon: Settings2 },
  ]},
];

const runs = [
  { name: "Odoo · Sales order lifecycle", project: "ERP Regression", time: "2 min ago", duration: "01:42", status: "Passed" },
  { name: "Fountain · Parent portal login", project: "School Management", time: "8 min ago", duration: "00:38", status: "Running" },
  { name: "RetailFlow · Stock adjustment", project: "Retail Operations", time: "21 min ago", duration: "02:16", status: "Failed" },
  { name: "Odoo · Customer creation", project: "ERP Regression", time: "Yesterday", duration: "00:54", status: "Passed" },
];


type ProjectRecord = { id: string; name: string; description: string; url: string; environment: string; domains: string[]; tests: string; lastRun: string; health: string; status: string };
type ProjectEnvironmentRecord = { id: string; name: string; base_url: string; is_default: boolean };


type AuthoringProject = { id: string; name: string };
type AuthoringTest = {
  id: string; title: string; description: string; status: string;
  draft_spec: { schema_version: number; steps: Array<Record<string, unknown>> };
  current_version_number: number | null;
  current_version_id: string | null;
  updated_at: string;
};
type ExecutionRecord = {
  id: string;
  status: "queued" | "running" | "passed" | "failed" | "cancelled";
  test_title: string;
  version_number: number;
  error_message: string;
  result: {
    duration_ms?: number;
    steps?: Array<{ step_id: string; action: string; status: string; duration_ms?: number; video_start_ms?: number; video_end_ms?: number; error?: string; url?: string; failure_screenshot?: string; artifact?: string }>;
    artifact_names?: string[];
  };
};

function TestLibraryScreen({ workspaceId }: { workspaceId: string }) {
  const [projects, setProjects] = useState<AuthoringProject[]>([]);
  const [projectId, setProjectId] = useState("");
  const [environments, setEnvironments] = useState<Array<{id:string;name:string;is_default:boolean}>>([]);
  const [environmentId, setEnvironmentId] = useState("");
  const [tests, setTests] = useState<AuthoringTest[]>([]);
  const [selected, setSelected] = useState<AuthoringTest | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [specText, setSpecText] = useState('{"schema_version":1,"steps":[]}');
  const [creating, setCreating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [latestRun, setLatestRun] = useState<ExecutionRecord | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);

  const loadProjects = async () => {
    const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Could not load projects.");
    const items = Array.isArray(data) ? data : (data.results || []);
    setProjects(items.map((item: any) => ({ id: item.id, name: item.name })));
    if (items.length && !projectId) setProjectId(items[0].id);
  };

  const loadTests = async (id: string) => {
    if (!id) { setTests([]); return; }
    const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${id}/tests/`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Could not load test cases.");
    const items = Array.isArray(data) ? data : (data.results || []);
    setTests(items);
    if (selected) {
      const refreshed = items.find((item: AuthoringTest) => item.id === selected.id);
      if (refreshed) { setSelected(refreshed); setSpecText(JSON.stringify(refreshed.draft_spec, null, 2)); }
      else setSelected(null);
    }
  };

  useEffect(() => {
    let cancelled = false;
    setLoading(true); setError(""); setSelected(null);
    fetch(`/api/backend/workspaces/${workspaceId}/projects/`)
      .then(async response => {
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Could not load projects.");
        const items = Array.isArray(data) ? data : (data.results || []);
        if (cancelled) return;
        const mapped = items.map((item: any) => ({ id: item.id, name: item.name }));
        setProjects(mapped);
        setProjectId(current => current && mapped.some((p: AuthoringProject) => p.id === current) ? current : (mapped[0]?.id || ""));
      })
      .catch(err => { if (!cancelled) setError(err.message || "Could not load projects."); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [workspaceId]);

  useEffect(() => {
    if (!projectId) { setEnvironments([]); setEnvironmentId(""); return; }
    let cancelled = false;
    fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/environments/`)
      .then(async response => {
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Could not load environments.");
        const items = Array.isArray(data) ? data : (data.results || []);
        if (!cancelled) {
          setEnvironments(items);
          setEnvironmentId(current => current && items.some((item:any)=>item.id===current) ? current : (items.find((item:any)=>item.is_default)?.id || items[0]?.id || ""));
        }
      }).catch(err => { if (!cancelled) setError(err.message || "Could not load environments."); });
    return () => { cancelled = true; };
  }, [workspaceId, projectId]);

  useEffect(() => {
    let cancelled = false;
    if (!projectId) { setTests([]); return; }
    fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/tests/`)
      .then(async response => {
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Could not load test cases.");
        if (!cancelled) setTests(Array.isArray(data) ? data : (data.results || []));
      })
      .catch(err => { if (!cancelled) setError(err.message || "Could not load test cases."); });
    return () => { cancelled = true; };
  }, [workspaceId, projectId]);

  useEffect(() => {
    if (!latestRun || !projectId || !["queued", "running"].includes(latestRun.status)) return;
    let cancelled = false;
    const refresh = async () => {
      try {
        const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/runs/${latestRun.id}/`);
        const data = await response.json();
        if (response.ok && !cancelled) setLatestRun(data);
      } catch { /* The next poll will retry transient network errors. */ }
    };
    void refresh();
    const timer = window.setInterval(refresh, 2500);
    return () => { cancelled = true; window.clearInterval(timer); };
  }, [workspaceId, projectId, latestRun?.id, latestRun?.status]);

  const selectTest = (test: AuthoringTest) => {
    setLatestRun(null);
    setSelected(test); setCreating(false); setTitle(test.title);
    setDescription(test.description || ""); setSpecText(JSON.stringify(test.draft_spec, null, 2));
    setError(""); setNotice("");
  };

  const createTest = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault(); setError(""); setNotice("");
    let spec: unknown;
    try { spec = JSON.parse(specText); } catch { setError("The test definition is not valid JSON."); return; }
    setSaving(true);
    try {
      const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/tests/`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, description, draft_spec: spec }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(typeof data === "object" ? JSON.stringify(data) : "Could not create test.");
      setSelected(data); setCreating(false); setTitle(data.title); setDescription(data.description || "");
      setSpecText(JSON.stringify(data.draft_spec, null, 2)); setNotice("Draft created.");
      await loadTests(projectId);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not create test."); }
    finally { setSaving(false); }
  };

  const saveDraft = async () => {
    if (!selected) return;
    setError(""); setNotice("");
    let spec: unknown;
    try { spec = JSON.parse(specText); } catch { setError("The test definition is not valid JSON."); return; }
    setSaving(true);
    try {
      const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/tests/${selected.id}/`, {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, description, draft_spec: spec }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(JSON.stringify(data));
      setSelected(data); setSpecText(JSON.stringify(data.draft_spec, null, 2));
      setNotice("Draft saved. Published versions remain unchanged.");
      await loadTests(projectId);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not save draft."); }
    finally { setSaving(false); }
  };

  const publish = async () => {
    if (!selected) return;
    setError(""); setNotice(""); setSaving(true);
    try {
      const saved = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/tests/${selected.id}/`, {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, description, draft_spec: JSON.parse(specText) }),
      });
      const savedData = await saved.json();
      if (!saved.ok) throw new Error(JSON.stringify(savedData));
      const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/tests/${selected.id}/publish/`, { method: "POST" });
      const data = await response.json();
      if (!response.ok) throw new Error(JSON.stringify(data));
      setNotice(`Published immutable version v${data.number}.`);
      await loadTests(projectId);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not publish this test."); }
    finally { setSaving(false); }
  };

  const startExecution = async () => {
    if (!selected?.current_version_id) return;
    setError(""); setNotice(""); setSaving(true);
    try {
      const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/runs/`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ test_version: selected.current_version_id, environment_id: environmentId }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(typeof data === "object" ? JSON.stringify(data) : "Could not queue execution.");
      setLatestRun(data);
      setNotice(`Execution queued for ${data.test_title} v${data.version_number}.`);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not queue execution."); }
    finally { setSaving(false); }
  };

  const archiveTest = async () => {
    if (!selected) return;
    setError(""); setNotice(""); setSaving(true);
    try {
      const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/tests/${selected.id}/archive/`, { method: "POST" });
      const data = await response.json();
      if (!response.ok) throw new Error(JSON.stringify(data));
      setSelected(data);
      setNotice("Test archived. Its published versions have been retained.");
      await loadTests(projectId);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not archive this test."); }
    finally { setSaving(false); }
  };

  const addNavigateStep = () => {
    try {
      const parsed = JSON.parse(specText);
      parsed.steps = [...(parsed.steps || []), { id: `step-${Date.now()}`, action: "navigate", url: "https://your-approved-app.example.com" }];
      setSpecText(JSON.stringify(parsed, null, 2));
    } catch { setError("Fix the JSON before adding a step."); }
  };
  const addClickStep = () => {
    try {
      const parsed = JSON.parse(specText);
      parsed.steps = [...(parsed.steps || []), { id: `step-${Date.now()}`, action: "click", locator: { strategy: "role", value: "button", name: "Continue" } }];
      setSpecText(JSON.stringify(parsed, null, 2));
    } catch { setError("Fix the JSON before adding a step."); }
  };

  return <div className="space-y-6">
    <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-end">
      <div><div className="mb-2 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[.2em] text-indigo-300"><FlaskConical size={13}/> Test authoring</div>
        <h1 className="text-3xl font-semibold tracking-tight text-gradient">Test library</h1>
        <p className="mt-2 max-w-2xl text-sm text-slate-500">Create structured browser workflows, maintain drafts, and publish immutable versions ready for execution.</p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <select value={projectId} onChange={e => { setProjectId(e.target.value); setSelected(null); setCreating(false); }} className="rounded-lg border border-white/10 bg-[#0b1220] px-3 py-2.5 text-xs text-slate-200 outline-none">
          {projects.map(project => <option key={project.id} value={project.id}>{project.name}</option>)}
        </select>
        <select value={environmentId} onChange={e=>setEnvironmentId(e.target.value)} aria-label="Execution environment" className="rounded-lg border border-white/10 bg-[#0b1220] px-3 py-2.5 text-xs text-slate-200 outline-none">
          {environments.map(environment=><option key={environment.id} value={environment.id}>{environment.name}</option>)}
        </select>
        <button disabled={!projectId} onClick={() => { setSelected(null); setCreating(true); setTitle(""); setDescription(""); setSpecText('{"schema_version":1,"steps":[]}'); setError(""); setNotice(""); }} className="flex items-center gap-2 rounded-lg bg-gradient-to-r from-indigo-500 to-indigo-400 px-4 py-2.5 text-xs font-semibold text-white disabled:opacity-40"><Plus size={14}/> New test</button>
      </div>
    </div>

    <div className="grid gap-4 sm:grid-cols-3">
      {[["Total tests", String(tests.length)],["Published", String(tests.filter(test => test.current_version_number !== null).length)],["Drafts", String(tests.filter(test => test.status === "draft").length)]].map(([label,value]) =>
        <div key={label} className="panel rounded-xl p-4"><div className="text-[10px] uppercase tracking-wider text-slate-500">{label}</div><div className="mt-2 text-2xl font-semibold">{value}</div></div>)}
    </div>

    {error && <div role="alert" className="rounded-xl border border-rose-400/20 bg-rose-400/[0.06] px-4 py-3 text-xs text-rose-300">{error}</div>}
    {notice && <div role="status" className="rounded-xl border border-emerald-400/20 bg-emerald-400/[0.06] px-4 py-3 text-xs text-emerald-300">{notice}</div>}
    {loading ? <div className="panel rounded-2xl p-10 text-center text-sm text-slate-500">Loading your projects…</div> : projects.length === 0 ? <div className="panel rounded-2xl p-10 text-center"><FolderKanban className="mx-auto mb-3 text-slate-600" size={24}/><div className="text-sm font-semibold">Create a project first</div><p className="mt-2 text-xs text-slate-500">Test cases are organised under a project and its approved application environment.</p></div> : <div className="grid gap-5 xl:grid-cols-[0.85fr_1.15fr]">
      <div className="panel overflow-hidden rounded-2xl">
        <div className="flex items-center justify-between border-b border-white/[0.07] px-5 py-4"><div><div className="text-sm font-semibold">Test cases</div><div className="mt-1 text-[10px] text-slate-500">{tests.length} in this project</div></div><Search size={15} className="text-slate-600"/></div>
        {tests.length === 0 ? <div className="px-5 py-12 text-center text-xs text-slate-500">No test cases yet. Create your first workflow.</div> :
          <div className="max-h-[620px] overflow-y-auto">{tests.map(test => <button key={test.id} onClick={() => selectTest(test)} className={`block w-full border-b border-white/[0.05] px-5 py-4 text-left transition hover:bg-white/[0.035] ${selected?.id === test.id ? "bg-indigo-400/[0.08]" : ""}`}>
            <div className="flex items-start justify-between gap-3"><div className="min-w-0"><div className="truncate text-xs font-semibold text-slate-200">{test.title}</div><div className="mt-1 line-clamp-2 text-[10px] text-slate-500">{test.description || "No description"}</div></div><span className={`shrink-0 rounded-full px-2 py-1 text-[9px] ${test.status === "published" ? "bg-emerald-400/10 text-emerald-300" : "bg-amber-400/10 text-amber-300"}`}>{test.status}</span></div>
            <div className="mt-3 flex items-center gap-3 text-[9px] text-slate-600"><span>{test.draft_spec?.steps?.length || 0} steps</span><span>·</span><span>{test.current_version_number ? `v${test.current_version_number} published` : "Not published"}</span></div>
          </button>)}</div>}
      </div>

      <div className="panel rounded-2xl p-5 md:p-6">
        {!creating && !selected ? <div className="flex min-h-[360px] flex-col items-center justify-center text-center"><div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-400/10 text-indigo-300"><Workflow size={21}/></div><div className="text-sm font-semibold">Your test workspace</div><p className="mt-2 max-w-sm text-xs leading-relaxed text-slate-500">Select a test case to edit its draft or create a new one. Publishing locks a numbered version for repeatable execution.</p></div> :
          <form onSubmit={creating ? createTest : (e => { e.preventDefault(); void saveDraft(); })} className="space-y-4">
            <div className="flex items-center justify-between gap-3"><div><div className="text-sm font-semibold">{creating ? "Create test case" : "Test definition"}</div><div className="mt-1 text-[10px] text-slate-500">{creating ? "Start with a clear workflow name and structured steps." : `Editing draft · ${selected?.current_version_number ? `published v${selected.current_version_number} is preserved` : "not yet published"}`}</div></div><span className="rounded-md border border-white/10 px-2 py-1 text-[9px] text-slate-500">SCHEMA v1</span></div>
            <label className="block"><span className="mb-2 block text-[10px] font-medium text-slate-400">Test name</span><input required maxLength={180} value={title} onChange={e=>setTitle(e.target.value)} placeholder="e.g. Create and confirm a sales order" className="w-full rounded-lg border border-white/10 bg-[#090f19] px-3 py-3 text-xs text-slate-200 outline-none focus:border-indigo-400/50"/></label>
            <label className="block"><span className="mb-2 block text-[10px] font-medium text-slate-400">Description</span><textarea value={description} onChange={e=>setDescription(e.target.value)} rows={2} placeholder="What business outcome should this test verify?" className="w-full resize-y rounded-lg border border-white/10 bg-[#090f19] px-3 py-3 text-xs text-slate-200 outline-none focus:border-indigo-400/50"/></label>
            <div className="flex flex-wrap items-center justify-between gap-2"><span className="text-[10px] font-medium text-slate-400">Structured steps · JSON</span><div className="flex gap-2"><button type="button" onClick={addNavigateStep} className="rounded-md border border-white/10 px-2.5 py-1.5 text-[9px] text-slate-400 hover:bg-white/[0.05]">+ Navigate</button><button type="button" onClick={addClickStep} className="rounded-md border border-white/10 px-2.5 py-1.5 text-[9px] text-slate-400 hover:bg-white/[0.05]">+ Click</button></div></div>
            <textarea spellCheck={false} value={specText} onChange={e=>setSpecText(e.target.value)} rows={15} className="w-full resize-y rounded-xl border border-white/10 bg-[#070c14] p-4 font-mono text-[11px] leading-relaxed text-indigo-100 outline-none focus:border-indigo-400/40" />
            <div className="rounded-lg border border-white/[0.07] bg-white/[0.02] p-3 text-[10px] leading-relaxed text-slate-500">Supported actions include navigate, click, fill, select, check, uncheck, hover, press, scroll, wait, assertions and screenshot. Tests run against an immutable published version in a separate local Playwright worker.</div>
            <div className="flex flex-wrap justify-between gap-2 pt-1"><button type="button" onClick={()=>{setSelected(null);setCreating(false);}} className="rounded-lg border border-white/10 px-4 py-2.5 text-xs text-slate-400">Close</button><div className="flex flex-wrap gap-2">{!creating && selected?.status !== "archived" && <><button type="button" disabled={saving} onClick={()=>void archiveTest()} className="rounded-lg border border-rose-400/20 bg-rose-400/[0.06] px-3 py-2.5 text-xs text-rose-300 disabled:opacity-50">Archive</button><button type="button" disabled={saving} onClick={()=>void publish()} className="rounded-lg border border-emerald-400/20 bg-emerald-400/10 px-4 py-2.5 text-xs font-semibold text-emerald-300 disabled:opacity-50">Publish version</button></>}{!creating && selected?.current_version_id && selected?.status !== "archived" && <button type="button" disabled={saving || latestRun?.status === "queued" || latestRun?.status === "running"} onClick={()=>void startExecution()} className="flex items-center gap-2 rounded-lg bg-sky-400 px-4 py-2.5 text-xs font-semibold text-slate-950 disabled:opacity-50"><Play size={12}/> Run v{selected.current_version_number}</button>}<button disabled={saving || (!creating && selected?.status === "archived")} className="rounded-lg bg-indigo-400 px-4 py-2.5 text-xs font-semibold text-slate-950 disabled:opacity-50">{saving ? "Saving…" : creating ? "Create draft" : "Save draft"}</button></div></div>
          </form>}
        {latestRun && <div className="mt-5 rounded-xl border border-white/[0.08] bg-[#080e18] p-4">
          <div className="flex flex-wrap items-center justify-between gap-2"><div><div className="text-xs font-semibold text-slate-200">Execution · v{latestRun.version_number}</div><div className="mt-1 text-[10px] text-slate-500">Run {latestRun.id.slice(0, 8)} · {latestRun.result?.duration_ms ? `${(latestRun.result.duration_ms / 1000).toFixed(1)}s` : "Waiting for worker"}</div></div><span className={`rounded-full px-2.5 py-1 text-[9px] font-semibold uppercase tracking-wider ${latestRun.status === "passed" ? "bg-emerald-400/10 text-emerald-300" : latestRun.status === "failed" ? "bg-rose-400/10 text-rose-300" : "bg-sky-400/10 text-sky-300"}`}>{latestRun.status}</span></div>
          {latestRun.error_message && <div className="mt-3 rounded-lg bg-rose-400/[0.06] p-3 text-[10px] text-rose-300">{latestRun.error_message}</div>}
          {latestRun.result?.steps?.length ? <div className="mt-3 space-y-2">{latestRun.result.steps.map((step,index)=><button type="button" key={step.step_id} disabled={step.video_start_ms === undefined || !latestRun.result?.artifact_names?.includes("execution.webm")} onClick={()=>{if(videoRef.current && step.video_start_ms !== undefined) videoRef.current.currentTime=Math.max(0,step.video_start_ms/1000);}} title="Jump to this step in the execution video" className="flex w-full items-start gap-2 rounded-lg border border-white/[0.05] px-3 py-2 text-left transition hover:bg-indigo-400/[0.06] disabled:cursor-default"><span className={step.status === "passed" ? "mt-0.5 text-[10px] text-emerald-300" : "mt-0.5 text-[10px] text-rose-300"}>{step.status === "passed" ? "✓" : "×"}</span><div className="min-w-0 flex-1"><div className="text-[10px] font-medium text-slate-300">{index+1}. {step.action} {step.video_start_ms !== undefined && <span className="ml-2 font-mono text-[9px] text-indigo-300">{(step.video_start_ms/1000).toFixed(1)}s ↗</span>}</div>{step.error && <div className="mt-1 break-words text-[9px] text-rose-300">{step.error}</div>}{step.url && <div className="mt-1 truncate text-[9px] text-slate-600">{step.url}</div>}</div><span className="text-[9px] text-slate-600">{step.duration_ms ?? 0}ms</span></button>)}</div> : latestRun.status === "queued" || latestRun.status === "running" ? <div className="mt-3 flex items-center gap-2 text-[10px] text-sky-300"><Activity size={12} className="animate-pulse"/> Worker is processing this test. This panel refreshes automatically.</div> : null}
          {latestRun.result?.artifact_names?.includes("execution.webm") && <div className="mt-4 overflow-hidden rounded-xl border border-white/10 bg-black"><div className="flex items-center justify-between border-b border-white/10 px-3 py-2"><span className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">Execution recording</span><span className="text-[9px] text-slate-500">Full session · visible cursor + click rings</span></div><video ref={videoRef} controls preload="metadata" playsInline className="aspect-video w-full bg-black" src={`/api/backend/workspaces/${workspaceId}/projects/${projectId}/runs/${latestRun.id}/artifacts/execution.webm/`}><track kind="captions" /></video></div>}
          {latestRun.result?.artifact_names?.length ? <div className="mt-4"><div className="mb-2 text-[9px] font-semibold uppercase tracking-wider text-slate-500">Evidence</div><div className="flex flex-wrap gap-2">{latestRun.result.artifact_names.map(name=><a key={name} target="_blank" rel="noreferrer" href={`/api/backend/workspaces/${workspaceId}/projects/${projectId}/runs/${latestRun.id}/artifacts/${encodeURIComponent(name)}/`} className="rounded-md border border-white/10 px-2.5 py-1.5 text-[9px] text-indigo-300 hover:bg-white/[0.04]">{name}</a>)}</div></div> : null}
        </div>}
      </div>
    </div>}
  </div>;
}

type AIPlan = {
  mode: "task" | "test";
  approval_policy: string;
  execution_policy: string;
  ready_for_review: boolean;
  questions: string[];
  summary: string;
  spec: { schema_version: number; steps: Array<Record<string, any>> };
  sensitive_steps: Array<{step_id:string;index:number;action:string;risk:"medium"|"high";reason:string}>;
  eligible_for_trusted_execution: boolean;
  execution_available: boolean;
  eligibility_reason: string;
  page_observed: boolean;
  observed_page: {title:string;url:string;control_count:number}|null;
  message: string;
};

function AIPlannerScreen({ workspaceId }: { workspaceId: string }) {
  const [projects, setProjects] = useState<Array<{id:string;name:string}>>([]);
  const [projectId, setProjectId] = useState("");
  const [environments, setEnvironments] = useState<Array<{id:string;name:string;base_url:string;is_default:boolean}>>([]);
  const [environmentId, setEnvironmentId] = useState("");
  const [secretAliases, setSecretAliases] = useState<Array<{id:string;name:string}>>([]);
  const [secretName, setSecretName] = useState("");
  const [secretValue, setSecretValue] = useState("");
  const [savingSecret, setSavingSecret] = useState(false);
  const [instruction, setInstruction] = useState("");
  const [mode, setMode] = useState<"task"|"test">("task");
  const [pageContext, setPageContext] = useState("");
  const [observedPage, setObservedPage] = useState<{title:string;url:string;control_count:number}|null>(null);
  const [plan, setPlan] = useState<AIPlan|null>(null);
  const [latestRun, setLatestRun] = useState<ExecutionRecord|null>(null);
  const [loading, setLoading] = useState(false);
  const [observing, setObserving] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  useEffect(() => {
    let cancelled = false;
    fetch(`/api/backend/workspaces/${workspaceId}/projects/`)
      .then(async response => {
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Could not load projects.");
        const items = Array.isArray(data) ? data : (data.results || []);
        if (!cancelled) {
          const mapped = items.map((item:any)=>({id:item.id,name:item.name}));
          setProjects(mapped);
          setProjectId(current => current && mapped.some((item:any)=>item.id===current) ? current : (mapped[0]?.id || ""));
        }
      }).catch(err=>{if(!cancelled)setError(err.message || "Could not load projects.");});
    return ()=>{cancelled=true;};
  }, [workspaceId]);
  useEffect(() => {
    if (!projectId) { setEnvironments([]); setEnvironmentId(""); return; }
    let cancelled = false;
    fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/environments/`)
      .then(async response => {
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Could not load environments.");
        const items = Array.isArray(data) ? data : (data.results || []);
        if (!cancelled) {
          setEnvironments(items);
          setEnvironmentId(current => current && items.some((item:any)=>item.id===current) ? current : (items.find((item:any)=>item.is_default)?.id || items[0]?.id || ""));
        }
      }).catch(err => { if (!cancelled) setError(err.message || "Could not load environments."); });
    return () => { cancelled = true; };
  }, [workspaceId, projectId]);
  useEffect(() => {
    if (!projectId || !environmentId) { setSecretAliases([]); return; }
    let cancelled = false;
    fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/environments/${environmentId}/secrets/`)
      .then(async response => {
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Could not load saved credential names.");
        if (!cancelled) setSecretAliases(Array.isArray(data) ? data : []);
      }).catch(err => { if (!cancelled) setError(err.message || "Could not load credentials."); });
    return () => { cancelled = true; };
  }, [workspaceId, projectId, environmentId]);
  const deleteSecret = async (secretId: string) => {
    if (!projectId || !environmentId) return;
    setError(""); setNotice("");
    try {
      const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/environments/${environmentId}/secrets/${secretId}/`, {method:"DELETE"});
      if (!response.ok) throw new Error("Could not delete credential.");
      setSecretAliases(items => items.filter(item => item.id !== secretId));
      setNotice("Credential deleted from this environment.");
    } catch (err) { setError(err instanceof Error ? err.message : "Could not delete credential."); }
  };
  const saveSecret = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!projectId || !environmentId || !secretName.trim() || !secretValue) return;
    setSavingSecret(true); setError(""); setNotice("");
    try {
      const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/environments/${environmentId}/secrets/`, {
        method: "POST", headers: {"Content-Type":"application/json"},
        body: JSON.stringify({name: secretName.trim().toLowerCase(), value: secretValue}),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || JSON.stringify(data) || "Could not save credential.");
      setSecretName(""); setSecretValue("");
      const refreshed = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/environments/${environmentId}/secrets/`);
      const list = await refreshed.json();
      if (refreshed.ok) setSecretAliases(Array.isArray(list) ? list : []);
      setNotice(`Credential "${data.name}" saved. Its value will not be shown again.`);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not save credential."); }
    finally { setSavingSecret(false); }
  };
  const observe = async () => {
    if (!projectId) return;
    setObserving(true); setError(""); setNotice(""); setPlan(null); setLatestRun(null);
    try {
      const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/ai/observe/`, {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({environment_id:environmentId})});
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || JSON.stringify(data) || "Could not inspect the application.");
      const page = data.page;
      setObservedPage({title:page.title,url:page.url,control_count:page.control_count});
      setPageContext(`Page title: ${page.title}\nCurrent URL: ${page.url}\nVisible page text:\n${page.text}\nVisible controls (JSON): ${JSON.stringify(page.controls)}`.slice(0,18000));
      setNotice(`Inspected ${page.title || page.url}. Found ${page.control_count} visible controls. Form values and credentials were not collected.`);
    } catch(err) { setError(err instanceof Error ? err.message : "Could not inspect the application."); }
    finally { setObserving(false); }
  };
  useEffect(() => {
    if (!latestRun || !projectId || !["queued","running"].includes(latestRun.status)) return;
    let cancelled = false;
    const refresh = async () => {
      try {
        const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/runs/${latestRun.id}/`);
        const data = await response.json();
        if (response.ok && !cancelled) setLatestRun(data);
      } catch { /* Retry on the next poll. */ }
    };
    void refresh();
    const timer = window.setInterval(refresh, 2500);
    return () => {cancelled=true;window.clearInterval(timer);};
  }, [workspaceId,projectId,latestRun?.id,latestRun?.status]);
  const executeTask = async () => {
    if (!plan || mode !== "task" || !plan.ready_for_review) return;
    setSaving(true); setError(""); setNotice("");
    try {
      const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/ai/execute/`, {
        method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({instruction,summary:plan.summary,spec:plan.spec,environment_id:environmentId}),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || JSON.stringify(data) || "Could not queue the task.");
      setLatestRun({id:data.run.id,status:data.run.status,test_title:data.run.test_title,version_number:1,error_message:"",result:{}});
      setNotice(data.message || "Task queued.");
    } catch(err) {setError(err instanceof Error?err.message:"Could not queue the task.");}
    finally {setSaving(false);}
  };
  const generate = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault(); setError(""); setNotice(""); setPlan(null); setLatestRun(null); setLoading(true);
    try {
      const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/ai/plan/`, {
        method:"POST", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({instruction,mode,page_context:pageContext,environment_id:environmentId}),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(typeof data === "object" ? (data.detail || JSON.stringify(data)) : "AI planning failed.");
      setPlan(data);
      if (data.observed_page) setObservedPage(data.observed_page);
    } catch(err) { setError(err instanceof Error ? err.message : "AI planning failed."); }
    finally { setLoading(false); }
  };
  const saveAsDraft = async () => {
    if (!plan || !projectId) return;
    setSaving(true); setError(""); setNotice("");
    try {
      const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/tests/`, {
        method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({title:plan.summary.slice(0,180),description:instruction,draft_spec:plan.spec}),
      });
      const data=await response.json();
      if(!response.ok) throw new Error(JSON.stringify(data));
      setNotice(`Saved "${data.title}" to the Test library as a draft. Review and publish it before running.`);
    } catch(err) {setError(err instanceof Error?err.message:"Could not save the test draft.");}
    finally {setSaving(false);}
  };
  return <div className="mx-auto max-w-5xl space-y-6">
    <div><div className="mb-2 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[.2em] text-indigo-300"><Sparkles size={13}/> Natural language automation</div>
      <h1 className="text-3xl font-semibold tracking-tight text-gradient">AI assistant</h1>
      <p className="mt-2 max-w-2xl text-sm text-slate-500">Describe the browser workflow. BrowserPilot turns it into a validated action plan for a one-time task or a reusable test.</p></div>
    <form onSubmit={generate} className="panel relative overflow-hidden rounded-2xl p-5 md:p-7">
      <div className="absolute -right-16 -top-16 h-56 w-56 rounded-full bg-indigo-500/[0.09] blur-3xl"/>
      <div className="relative space-y-5">
        <div className="grid gap-4 sm:grid-cols-[1fr_auto]">
          <label className="block"><span className="mb-2 block text-[10px] font-semibold uppercase tracking-wider text-slate-400">Project / application</span>
            <select required value={projectId} onChange={e=>{setProjectId(e.target.value);setPlan(null);setObservedPage(null);setPageContext("");setLatestRun(null);}} className="w-full rounded-lg border border-white/10 bg-[#090f19] px-3 py-3 text-xs text-slate-200 outline-none focus:border-indigo-400/50">
              {projects.length===0 && <option value="">No projects available</option>}
              {projects.map(project=><option key={project.id} value={project.id}>{project.name}</option>)}
            </select>
          </label>
          <div><span className="mb-2 block text-[10px] font-semibold uppercase tracking-wider text-slate-400">Execution mode</span>
            <div className="flex rounded-lg border border-white/10 bg-[#090f19] p-1">
              <button type="button" onClick={()=>{setMode("task");setPlan(null);}} className={`rounded-md px-4 py-2.5 text-xs ${mode==="task"?"bg-indigo-400/15 text-indigo-200":"text-slate-500"}`}>One-time task</button>
              <button type="button" onClick={()=>{setMode("test");setPlan(null);}} className={`rounded-md px-4 py-2.5 text-xs ${mode==="test"?"bg-indigo-400/15 text-indigo-200":"text-slate-500"}`}>Reusable test</button>
            </div>
          </div>
        </div>
        <label className="block"><span className="mb-2 block text-[10px] font-semibold uppercase tracking-wider text-slate-400">Target environment</span>
          <select required value={environmentId} onChange={e=>{setEnvironmentId(e.target.value);setPlan(null);setLatestRun(null);}} className="w-full rounded-lg border border-white/10 bg-[#090f19] px-3 py-3 text-xs text-slate-200 outline-none focus:border-indigo-400/50">
            {environments.map(environment=><option key={environment.id} value={environment.id}>{environment.name} · {environment.base_url}</option>)}
          </select>
          <p className="mt-1 text-[10px] text-slate-600">Each environment has its own URL and isolated credentials.</p>
        </label>
        <label className="block"><span className="mb-2 block text-[10px] font-semibold uppercase tracking-wider text-slate-400">What should BrowserPilot do?</span>
          <textarea required minLength={8} maxLength={6000} rows={5} value={instruction} onChange={e=>setInstruction(e.target.value)} placeholder="Example: Open Purchases, create a purchase order for the supplier and products I specify, confirm it, then print the order…" className="w-full resize-y rounded-xl border border-white/10 bg-[#080e18] p-4 text-sm leading-relaxed text-slate-100 outline-none placeholder:text-slate-600 focus:border-indigo-400/50"/>
        </label>
        <details className="rounded-lg border border-white/[0.07] bg-white/[0.02] p-3">
          <summary className="cursor-pointer text-[10px] font-semibold text-slate-400">Advanced · page context (optional)</summary>
          <p className="my-2 text-[10px] leading-relaxed text-slate-600">Paste sanitized visible UI or accessibility information to help the planner select real controls. Never include passwords, cookies, tokens or payment details.</p>
          <textarea rows={4} maxLength={20000} value={pageContext} onChange={e=>setPageContext(e.target.value)} placeholder="Visible page headings, button names, form labels…" className="w-full rounded-lg border border-white/10 bg-[#080e18] p-3 text-xs text-slate-200 outline-none"/>
        </details>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-[10px] text-slate-500"><ShieldCheck size={13} className="text-emerald-300"/> Trusted policy · environment and high-impact restrictions apply</div>
          <div className="flex flex-wrap gap-2"><button type="button" disabled={observing || !projectId} onClick={()=>void observe()} className="flex items-center gap-2 rounded-lg border border-white/10 bg-white/[0.035] px-4 py-3 text-xs font-semibold text-slate-300 disabled:opacity-50"><Search size={13}/>{observing?"Inspecting…":"Inspect live app"}</button><button disabled={loading || !projectId || !instruction.trim()} className="flex items-center gap-2 rounded-lg bg-gradient-to-r from-indigo-500 to-indigo-400 px-5 py-3 text-xs font-semibold text-white shadow-glow disabled:opacity-50"><Sparkles size={14}/>{loading?"Planning workflow…":"Generate action plan"}</button></div>
        </div>
      </div>
    </form>
    <section className="panel rounded-2xl p-5 md:p-6">
      <div className="mb-4 flex items-start justify-between gap-3"><div><h2 className="text-sm font-semibold text-slate-100">Environment credentials</h2><p className="mt-1 text-[11px] text-slate-500">Store login values securely for the selected environment. AI sees aliases only; values are never returned after saving.</p></div><span className="rounded-full border border-emerald-300/15 bg-emerald-300/[0.05] px-2.5 py-1 text-[9px] text-emerald-200">Encrypted vault</span></div>
      <form onSubmit={saveSecret} className="grid gap-3 sm:grid-cols-[1fr_1.3fr_auto]">
        <input required pattern="[a-z][a-z0-9_]{1,63}" value={secretName} onChange={e=>setSecretName(e.target.value)} placeholder="odoo_username" className="min-w-0 rounded-lg border border-white/10 bg-[#090f19] px-3 py-3 text-xs text-slate-200 outline-none focus:border-indigo-400/50"/>
        <input required type="password" autoComplete="new-password" value={secretValue} onChange={e=>setSecretValue(e.target.value)} placeholder="Credential value (hidden)" className="min-w-0 rounded-lg border border-white/10 bg-[#090f19] px-3 py-3 text-xs text-slate-200 outline-none focus:border-indigo-400/50"/>
        <button disabled={savingSecret || !environmentId} className="rounded-lg bg-indigo-400/15 px-4 py-3 text-xs font-semibold text-indigo-200 disabled:opacity-50">{savingSecret?"Saving…":"Save credential"}</button>
      </form>
      <div className="mt-4 flex flex-wrap items-center gap-2"><span className="text-[10px] text-slate-500">Available aliases:</span>{secretAliases.length ? secretAliases.map(item=><span key={item.id} className="inline-flex items-center gap-2 rounded-md border border-white/[0.08] bg-white/[0.03] px-2 py-1 font-mono text-[10px] text-slate-300">{item.name}<button type="button" onClick={()=>void deleteSecret(item.id)} aria-label={`Delete ${item.name}`} className="text-slate-600 transition hover:text-rose-300">×</button></span>) : <span className="text-[10px] text-slate-600">No credentials saved for this environment.</span>}</div>
      <p className="mt-3 text-[10px] leading-relaxed text-slate-600">Use an alias in your instruction, for example “sign in using odoo_username and odoo_password”. BrowserPilot inserts {"{{secret:alias}}"} placeholders into fill actions. Never paste passwords into the instruction or AI chat.</p>
    </section>
    {observedPage && <div className="flex flex-wrap items-center gap-3 rounded-xl border border-emerald-300/15 bg-emerald-300/[0.04] p-3 text-[10px] text-emerald-200"><CheckCircle2 size={14}/><span className="font-semibold">{observedPage.title || "Application inspected"}</span><span className="text-slate-500">{observedPage.control_count} visible controls</span><span className="ml-auto max-w-full truncate text-slate-500">{observedPage.url}</span></div>}
    {error && <div role="alert" className="rounded-xl border border-rose-400/20 bg-rose-400/[0.06] p-4 text-xs text-rose-300">{error}</div>}
    {notice && <div role="status" className="rounded-xl border border-emerald-400/20 bg-emerald-400/[0.06] p-4 text-xs text-emerald-300">{notice}</div>}
    {plan && <div className="panel space-y-5 rounded-2xl p-5 md:p-7">
      <div className="flex flex-wrap items-start justify-between gap-3"><div><div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-indigo-300">Generated plan · {plan.mode==="task"?"One-time task":"Reusable test"}</div><h2 className="text-lg font-semibold text-slate-100">{plan.summary}</h2><p className="mt-1 text-xs text-slate-500">{plan.message}</p></div><span className="rounded-full border border-amber-300/20 bg-amber-300/[0.06] px-3 py-1.5 text-[10px] font-medium text-amber-200">Review required</span></div>
      {plan.questions.length>0 && <div className="rounded-xl border border-amber-300/20 bg-amber-300/[0.05] p-4"><div className="mb-2 text-xs font-semibold text-amber-200">More information needed</div><ul className="list-disc space-y-1 pl-5 text-xs text-slate-300">{plan.questions.map((question,index)=><li key={index}>{question}</li>)}</ul></div>}
      <div><div className="mb-3 flex items-center justify-between"><span className="text-xs font-semibold text-slate-200">Action sequence</span><span className="text-[10px] text-slate-500">{plan.spec.steps.length} steps</span></div>
        <div className="space-y-2">{plan.spec.steps.map((step,index)=><div key={step.id||index} className="flex items-start gap-3 rounded-lg border border-white/[0.06] bg-white/[0.02] p-3"><span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-indigo-400/10 text-[10px] font-semibold text-indigo-200">{index+1}</span><div className="min-w-0 flex-1"><div className="text-xs font-semibold text-slate-200">{String(step.action).replaceAll("_"," ")}</div><div className="mt-1 break-words font-mono text-[10px] text-slate-500">{step.locator ? `${step.locator.strategy}: ${step.locator.name || step.locator.value}` : step.url || step.expected || step.value || step.name || ""}</div></div>{plan.sensitive_steps.some(item=>item.step_id===step.id) && <span className="shrink-0 rounded-md bg-amber-300/10 px-2 py-1 text-[9px] text-amber-200">Sensitive</span>}</div>)}</div>
      </div>
      {plan.sensitive_steps.length>0 && <div className="rounded-xl border border-amber-300/20 bg-amber-300/[0.04] p-4"><div className="mb-2 flex items-center gap-2 text-xs font-semibold text-amber-200"><LockKeyhole size={13}/> Sensitive actions detected</div><div className="space-y-1">{plan.sensitive_steps.map(item=><p key={item.step_id} className="text-[10px] text-slate-400">{item.risk.toUpperCase()} · {item.reason}</p>)}</div>{plan.eligibility_reason && <p className="mt-2 text-[10px] text-amber-200">{plan.eligibility_reason}</p>}</div>}
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-white/[0.07] pt-4"><div className="text-[10px] text-slate-500">Validated Test Spec v1 · Awaiting execution</div><div className="flex flex-wrap gap-2">{plan.mode==="test" && plan.ready_for_review && <button disabled={saving} onClick={()=>void saveAsDraft()} className="rounded-lg bg-indigo-400 px-4 py-2.5 text-xs font-semibold text-slate-950 disabled:opacity-50">{saving?"Saving draft…":"Save as test draft"}</button>}{plan.mode==="task" && plan.ready_for_review && <button disabled={saving || !plan.eligible_for_trusted_execution} onClick={()=>void executeTask()} className="flex items-center gap-2 rounded-lg bg-gradient-to-r from-indigo-500 to-indigo-400 px-4 py-2.5 text-xs font-semibold text-white disabled:opacity-40"><Play size={13}/>{saving?"Queueing task…":"Run task"}</button>}</div></div>
    </div>}
    {latestRun && <div className="panel space-y-4 rounded-2xl p-5 md:p-7">
      <div className="flex flex-wrap items-center justify-between gap-3"><div><div className="text-[10px] font-semibold uppercase tracking-wider text-indigo-300">Browser execution</div><h2 className="mt-1 text-base font-semibold text-slate-100">{latestRun.test_title}</h2><p className="mt-1 text-[10px] text-slate-500">Run {latestRun.id}</p></div><span className={`rounded-full px-3 py-1.5 text-[10px] font-semibold ${latestRun.status==="passed"?"bg-emerald-300/10 text-emerald-200":latestRun.status==="failed"?"bg-rose-300/10 text-rose-200":"bg-sky-300/10 text-sky-200"}`}>{latestRun.status.toUpperCase()}</span></div>
      {["queued","running"].includes(latestRun.status) && <div className="flex items-center gap-3 rounded-xl border border-sky-300/10 bg-sky-300/[0.04] p-4 text-xs text-sky-200"><Activity size={15}/> Browser worker is executing the workflow. This panel refreshes automatically.</div>}
      {latestRun.status==="failed" && <div className="rounded-xl border border-rose-300/15 bg-rose-300/[0.04] p-3 text-xs text-rose-200">{latestRun.error_message || "The browser task failed. Review the step evidence below."}</div>}
      {latestRun.result?.artifact_names?.includes("execution.webm") && <div><div className="mb-2 text-xs font-semibold text-slate-200">Recorded browser session</div><video controls playsInline preload="metadata" className="w-full rounded-xl border border-white/10 bg-black" src={`/api/backend/workspaces/${workspaceId}/projects/${projectId}/runs/${latestRun.id}/artifacts/execution.webm/`}/></div>}
      {latestRun.result?.steps?.length ? <div><div className="mb-2 text-xs font-semibold text-slate-200">Execution steps</div><div className="space-y-2">{latestRun.result.steps.map((step,index)=><div key={step.step_id} className="flex items-start gap-3 rounded-lg border border-white/[0.06] bg-white/[0.02] p-3"><span className="text-[10px] text-slate-500">{index+1}</span><div className="min-w-0 flex-1"><div className="text-xs text-slate-200">{step.action.replaceAll("_"," ")}</div>{step.error&&<div className="mt-1 text-[10px] text-rose-300">{step.error}</div>}</div><span className={`text-[10px] ${step.status==="passed"?"text-emerald-300":"text-rose-300"}`}>{step.status}</span></div>)}</div></div>:null}
      {latestRun.result?.artifact_names?.length ? <div className="text-[10px] text-slate-500">Evidence: {latestRun.result.artifact_names.join(", ")}</div>:null}
    </div>}
  </div>;
}

function WorkspaceScreen({ active, mode, workspaceId }: { active: string; mode: "Developer" | "Business"; workspaceId: string }) {
  const [search, setSearch] = useState("");
  const [creating, setCreating] = useState(false);
  const [editing, setEditing] = useState(false);
  const [environments, setEnvironments] = useState<ProjectEnvironmentRecord[]>([]);
  const [newEnvironmentName, setNewEnvironmentName] = useState("");
  const [newEnvironmentUrl, setNewEnvironmentUrl] = useState("");
  const [environmentError, setEnvironmentError] = useState("");
  const [selectedProject, setSelectedProject] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [url, setUrl] = useState("");
  const [environment, setEnvironment] = useState("Staging");
  const [domains, setDomains] = useState("");
  const [projects, setProjects] = useState<ProjectRecord[]>([]);
  const [loadingProjects, setLoadingProjects] = useState(false);
  const [apiError, setApiError] = useState("");
  useEffect(() => {
    if (active !== "Projects" || !workspaceId) return;
    let cancelled = false;
    setLoadingProjects(true);
    setProjects([]); setSelectedProject(null); setApiError("");
    fetch(`/api/backend/workspaces/${workspaceId}/projects`)
      .then(async response => {
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || "Could not load projects.");
        const items = Array.isArray(data) ? data : (data.results || []);
        if (!cancelled) setProjects(items.map((p: any) => ({
          id: p.id, name: p.name, description: p.description || "", url: p.application_url,
          environment: p.environment.charAt(0).toUpperCase() + p.environment.slice(1),
          domains: p.allowed_hosts || [], tests: "—", lastRun: "—", health: p.status === "active" ? "Configured" : p.status, status: p.status,
        })));
      })
      .catch(error => { if (!cancelled) setApiError(error.message || "Could not load projects."); })
      .finally(() => { if (!cancelled) setLoadingProjects(false); });
    return () => { cancelled = true; };
  }, [active, workspaceId]);
  const pages: Record<string, {title:string;description:string;action:string;stats:string[][];headers:string[];rows:string[][]}> = {
    "Test library":{title:"Test library",description:"Reusable, versioned test cases for your critical business workflows.",action:"Create a test",stats:[["248","Test cases"],["18","Drafts"],["96.8%","Pass rate"]],headers:["TEST","PROJECT","TYPE","UPDATED","STATUS"],rows:[["Sales order lifecycle","Odoo ERP","End-to-end","Today","Published"],["Parent portal login","Fountain School","Authentication","Yesterday","Published"],["Stock adjustment","RetailFlow","Regression","Nov 26","Draft"],["Customer creation","Odoo ERP","Functional","Nov 25","Published"]]},
    "Test suites":{title:"Test suites",description:"Organise related tests into repeatable regression and release-validation suites.",action:"New suite",stats:[["16","Suites"],["7","Scheduled"],["42 min","Average duration"]],headers:["SUITE","PROJECT","TESTS","LAST EXECUTION","STATUS"],rows:[["ERP release regression","Odoo ERP","42 tests","Today, 08:30","Passed"],["School portal smoke","Fountain School","12 tests","Yesterday","Passed"],["Retail critical paths","RetailFlow","26 tests","Nov 26","Needs review"]]},
    "Executions":{title:"Test executions",description:"Inspect runs, compare outcomes and investigate failures across your projects.",action:"Run tests",stats:[["1,284","Total runs"],["96.8%","Pass rate"],["3","In progress"]],headers:["EXECUTION","PROJECT","STARTED","DURATION","RESULT"],rows:[["ERP release regression","Odoo ERP","Today, 08:30","04:18","Passed"],["Parent portal login","Fountain School","Today, 08:22","Running","Running"],["Stock adjustment","RetailFlow","Today, 08:05","02:16","Failed"]]},
    "Live sessions":{title:"Live browser sessions",description:"Observe active browser runs, current steps and captured evidence.",action:"View executions",stats:[["2","Active sessions"],["1","Queued"],["2","Healthy workers"]],headers:["SESSION","PROJECT","WORKER","CURRENT STEP","STATE"],rows:[["BP-SESSION-014","Odoo ERP","Remote Chromium","Submitting sales order","Running"],["BP-SESSION-013","Fountain School","Local agent","Verifying parent login","Running"]]},
    "Schedules":{title:"Schedules",description:"Automate recurring checks and monitor important application workflows.",action:"Create schedule",stats:[["7","Active schedules"],["28","Runs this week"],["2","Upcoming"]],headers:["SCHEDULE","SUITE","FREQUENCY","NEXT RUN","STATE"],rows:[["Morning smoke checks","ERP smoke","Weekdays · 08:00","Tomorrow, 08:00","Active"],["Nightly regression","Full regression","Daily · 23:00","Today, 23:00","Active"]]},
    "Reports":{title:"Quality reports",description:"Understand reliability trends, release readiness and recurring failure patterns.",action:"Generate report",stats:[["96.8%","Overall pass rate"],["14","Failures detected"],["5","Flaky tests"]],headers:["REPORT","SCOPE","PERIOD","GENERATED","FORMAT"],rows:[["Monthly quality summary","All projects","November 2026","Today","PDF"],["ERP release readiness","Odoo ERP","Release 2.4","Yesterday","PDF"]]},
    "AI configuration":{title:"AI configuration",description:"Manage model providers, routing policies and credentials for this workspace.",action:"Add provider",stats:[["0","Connected providers"],["Smart","Routing strategy"],["Automatic","Fallback policy"]],headers:["PROVIDER","MODEL","SCOPE","CREDENTIAL","STATUS"],rows:[["No provider connected","—","Workspace","Not configured","Setup required"]]},
    "Agents & workers":{title:"Agents & workers",description:"Manage remote browser capacity and customer-installed local agents.",action:"Register agent",stats:[["2","Registered workers"],["2","Healthy"],["1","Queued job"]],headers:["WORKER","TYPE","CAPABILITIES","LAST HEARTBEAT","STATE"],rows:[["browserpilot-cloud-01","Remote","Chromium · Linux","Just now","Healthy"],["bc-labs-workstation","Local agent","Chromium · Windows","1 min ago","Healthy"]]},
    "Team & access":{title:"Team & access",description:"Invite collaborators and manage workspace roles and permissions.",action:"Invite member",stats:[["4","Members"],["2","Developers"],["1","Business user"]],headers:["MEMBER","EMAIL","ROLE","LAST ACTIVE","STATE"],rows:[["Workspace admin","admin@bclabs.example","Owner","Today","Active"],["QA Engineer","qa@bclabs.example","Developer","Yesterday","Active"]]},
    "Settings":{title:"Workspace settings",description:"Configure execution limits, security, browser defaults and artifact retention.",action:"Edit settings",stats:[["7 days","Artifact retention"],["2","Max concurrency"],["Hybrid","AI billing"]],headers:["SETTING","CURRENT VALUE","DESCRIPTION"],rows:[["Execution concurrency","2 parallel sessions","Workspace limit"],["Default browser","Chromium","Browser used for new runs"],["Artifact retention","7 days","Evidence retention policy"]]}
  };
  const projectRows = projects.map(p=>[p.name,p.environment,p.tests,p.lastRun,p.health]);
  const page = active==="Projects" ? {title:"Your projects",description:"Connect applications and group the workflows you need to validate.",action:"New project",stats:[[String(projects.length),"Total projects"],[String(new Set(projects.map(p=>p.environment)).size),"Environments"],[String(projects.filter(p=>p.status!=="active").length),"Need attention"]],headers:["PROJECT","ENVIRONMENT","TESTS","LAST RUN","HEALTH"],rows:projectRows} : pages[active] || pages["Test library"];
  const rows = page.rows.filter(row=>row.join(" ").toLowerCase().includes(search.toLowerCase()));
  const closeForm = () => {setCreating(false);setEditing(false);setError("");setName("");setDescription("");setUrl("");setEnvironment("Staging");setDomains("");};
  const submitProject = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault(); setError("");
    let parsed: URL;
    try { parsed = new URL(url.trim()); } catch {setError("Enter a valid application URL, including https://.");return;}
    if (parsed.protocol!=="https:" && parsed.protocol!=="http:") {setError("Only HTTP and HTTPS URLs are supported.");return;}
    if (projects.some(p=>p.name.toLowerCase()===name.trim().toLowerCase() && (!editing || p.name!==selectedProject))) {setError("A project with this name already exists.");return;}
    const host=parsed.hostname.toLowerCase();
    const hostList=domains.split(",").map(d=>d.trim().toLowerCase()).filter(Boolean);
    if (!hostList.includes(host)) hostList.unshift(host);
    try {
      const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects${editing && selected ? `/${selected.id}` : ""}`, {
        method: editing ? "PATCH" : "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: name.trim(), description: description.trim(), application_url: parsed.toString(), environment: environment.toLowerCase(), allowed_domains: hostList }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.name?.[0] || data.application_url?.[0] || data.detail || "Project could not be created.");
      const project: ProjectRecord = { id: data.id, name: data.name, description: data.description || "", url: data.application_url, environment: data.environment.charAt(0).toUpperCase() + data.environment.slice(1), domains: data.allowed_hosts || hostList, tests: "—", lastRun: "—", health: data.status === "active" ? "Configured" : data.status, status: data.status };
      setProjects(current => editing ? current.map(item => item.id === project.id ? project : item) : [project, ...current]);
      setSelectedProject(project.name); closeForm();
    } catch (err) { setError(err instanceof Error ? err.message : "Project could not be created."); }
  };
  const selected=projects.find(p=>p.name===selectedProject);
  useEffect(() => {
    if (!selected || active !== "Projects") { setEnvironments([]); return; }
    let cancelled = false;
    setEnvironmentError("");
    fetch(`/api/backend/workspaces/${workspaceId}/projects/${selected.id}/environments`)
      .then(async response => { const data = await response.json(); if (!response.ok) throw new Error(data.detail || "Could not load environments."); const items = Array.isArray(data) ? data : (data.results || []); if (!cancelled) setEnvironments(items); })
      .catch(err => { if (!cancelled) setEnvironmentError(err.message || "Could not load environments."); });
    return () => { cancelled = true; };
  }, [selected?.id, active, workspaceId]);
  const editSelected = () => {
    if (!selected) return;
    setName(selected.name); setDescription(selected.description); setUrl(selected.url);
    setEnvironment(selected.environment); setDomains(selected.domains.join(", "));
    setEditing(true); setCreating(true); setError("");
  };
  const archiveSelected = async () => {
    if (!selected) return;
    const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${selected.id}`, {
      method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status: "archived" }),
    });
    const data = await response.json();
    if (!response.ok) { setApiError(data.detail || "Could not archive project."); return; }
    setProjects(current => current.map(item => item.id === selected.id ? { ...item, status: "archived", health: "archived" } : item));
  };
  const addEnvironment = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault(); setEnvironmentError("");
    if (!selected) return;
    const response = await fetch(`/api/backend/workspaces/${workspaceId}/projects/${selected.id}/environments`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: newEnvironmentName.trim(), base_url: newEnvironmentUrl.trim(), is_default: false }),
    });
    const data = await response.json();
    if (!response.ok) { setEnvironmentError(data.base_url?.[0] || data.name?.[0] || data.detail || "Could not add environment."); return; }
    setEnvironments(current => [...current, data]); setNewEnvironmentName(""); setNewEnvironmentUrl("");
  };
  return <div className="animate-in">
    <div className="mb-8 flex flex-col justify-between gap-5 xl:flex-row xl:items-end"><div><div className="mb-3 text-[10px] font-semibold uppercase tracking-[.2em] text-indigo-300">WORKSPACE / {active.toUpperCase()}</div><h1 className="text-3xl font-semibold tracking-tight text-gradient md:text-[38px]">{selected&&active==="Projects"?selected.name:page.title}</h1><p className="mt-2 max-w-2xl text-sm text-slate-500">{selected&&active==="Projects"?selected.description:page.description}</p></div><button onClick={()=>{setSelectedProject(null);setCreating(!creating);}} className="flex items-center justify-center gap-2 self-start rounded-lg bg-gradient-to-r from-indigo-500 to-indigo-400 px-4 py-2.5 text-xs font-semibold text-white shadow-glow hover:brightness-110"><Plus size={14}/>{page.action}</button></div>
    {creating&&active==="Projects"&&<form onSubmit={submitProject} className="panel mb-6 rounded-2xl border border-indigo-300/20 p-5 md:p-6"><div className="mb-5"><div className="text-sm font-semibold">{editing ? "Edit project" : "Create a project"}</div><p className="mt-1 text-[11px] text-slate-500">Register an application before adding tests or browser agents.</p></div><div className="grid gap-4 md:grid-cols-2">
      <label className="block"><span className="mb-2 block text-[11px] font-medium text-slate-300">Project name *</span><input required maxLength={80} value={name} onChange={e=>setName(e.target.value)} placeholder="e.g. Customer portal" className="w-full rounded-lg border border-white/10 bg-[#090f19] px-3 py-3 text-xs text-slate-100 outline-none placeholder:text-slate-600 focus:border-indigo-400/50"/></label>
      <label className="block"><span className="mb-2 block text-[11px] font-medium text-slate-300">Application URL *</span><input required type="url" value={url} onChange={e=>setUrl(e.target.value)} placeholder="https://staging.example.com" className="w-full rounded-lg border border-white/10 bg-[#090f19] px-3 py-3 text-xs text-slate-100 outline-none placeholder:text-slate-600 focus:border-indigo-400/50"/></label>
      <label className="block"><span className="mb-2 block text-[11px] font-medium text-slate-300">Environment</span><select value={environment} onChange={e=>setEnvironment(e.target.value)} className="w-full rounded-lg border border-white/10 bg-[#090f19] px-3 py-3 text-xs text-slate-100 outline-none"><option>Development</option><option>Staging</option><option>Production</option></select></label>
      <label className="block"><span className="mb-2 block text-[11px] font-medium text-slate-300">Allowed browser domains</span><input value={domains} onChange={e=>setDomains(e.target.value)} placeholder="staging.example.com, auth.example.com" className="w-full rounded-lg border border-white/10 bg-[#090f19] px-3 py-3 text-xs text-slate-100 outline-none placeholder:text-slate-600"/><span className="mt-1 block text-[10px] text-slate-600">Comma-separated hostnames. The app hostname is automatically included.</span></label>
      <label className="block md:col-span-2"><span className="mb-2 block text-[11px] font-medium text-slate-300">Description</span><textarea value={description} onChange={e=>setDescription(e.target.value)} rows={3} maxLength={500} placeholder="What does this application do, and which workflows should BrowserPilot validate?" className="w-full resize-y rounded-lg border border-white/10 bg-[#090f19] px-3 py-3 text-xs text-slate-100 outline-none placeholder:text-slate-600"/></label>
    </div>{error&&<div role="alert" className="mt-4 rounded-lg border border-rose-400/20 bg-rose-400/[0.07] px-3 py-2.5 text-[11px] text-rose-300">{error}</div>}<div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-white/[0.07] pt-4"><p className="max-w-lg text-[10px] leading-relaxed text-slate-600">Allowlisting is recorded in this prototype only. The backend must enforce network restrictions before browser execution is enabled.</p><div className="flex gap-2"><button type="button" onClick={closeForm} className="rounded-lg border border-white/10 px-4 py-2.5 text-[11px] text-slate-300">Cancel</button><button type="submit" className="rounded-lg bg-indigo-400 px-4 py-2.5 text-[11px] font-semibold text-slate-950 hover:bg-indigo-300">{editing ? "Save changes" : "Create project"}</button></div></div></form>}
    {apiError&&active==="Projects"&&<div role="alert" className="mb-4 rounded-xl border border-rose-400/20 bg-rose-400/[0.06] p-3 text-xs text-rose-300">{apiError}</div>}
    {selected&&active==="Projects"&&<div className="panel mb-6 rounded-2xl p-5 md:p-6"><div className="mb-4 flex flex-wrap items-center justify-between gap-3"><div className="text-sm font-semibold">Project overview</div><div className="flex gap-2"><button onClick={editSelected} className="rounded-lg border border-white/10 px-3 py-2 text-[10px] text-slate-300 hover:bg-white/5">Edit project</button>{selected.status !== "archived" && <button onClick={archiveSelected} className="rounded-lg border border-amber-300/20 px-3 py-2 text-[10px] text-amber-200 hover:bg-amber-300/5">Archive</button>}<button onClick={()=>setSelectedProject(null)} className="rounded-lg border border-white/10 px-3 py-2 text-[10px] text-indigo-300">Back</button></div></div><div className="grid gap-4 md:grid-cols-2"><div><div className="text-[10px] uppercase tracking-wider text-slate-600">Application URL</div><div className="mt-1 break-all text-xs text-slate-200">{selected.url}</div></div><div><div className="text-[10px] uppercase tracking-wider text-slate-600">Environment</div><div className="mt-1 text-xs text-slate-200">{selected.environment}</div></div><div className="md:col-span-2"><div className="text-[10px] uppercase tracking-wider text-slate-600">Allowed hostnames</div><div className="mt-2 flex flex-wrap gap-2">{selected.domains.map(d=><span key={d} className="rounded-md border border-white/10 bg-white/[0.03] px-2.5 py-1 text-[10px] text-slate-300">{d}</span>)}</div></div></div>
      <div className="mt-6 border-t border-white/[0.07] pt-5"><div className="mb-3 text-[10px] font-semibold uppercase tracking-wider text-slate-500">Project environments</div>{environments.length ? <div className="space-y-2">{environments.map(env=><div key={env.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-white/[0.07] bg-white/[0.02] px-3 py-3"><div><div className="text-xs font-medium text-slate-200">{env.name}{env.is_default && <span className="ml-2 rounded bg-indigo-400/10 px-2 py-0.5 text-[9px] text-indigo-200">Default</span>}</div><div className="mt-1 break-all text-[10px] text-slate-500">{env.base_url}</div></div></div>)}</div> : <p className="text-[11px] text-slate-500">No environment records yet.</p>}
      <form onSubmit={addEnvironment} className="mt-4 grid gap-2 md:grid-cols-[1fr_1.5fr_auto]"><input required value={newEnvironmentName} onChange={e=>setNewEnvironmentName(e.target.value)} placeholder="Environment name (e.g. QA)" className="rounded-lg border border-white/10 bg-[#090f19] px-3 py-2.5 text-[11px] outline-none"/><input required type="url" value={newEnvironmentUrl} onChange={e=>setNewEnvironmentUrl(e.target.value)} placeholder="https://qa.example.com" className="rounded-lg border border-white/10 bg-[#090f19] px-3 py-2.5 text-[11px] outline-none"/><button className="rounded-lg bg-indigo-400/15 px-3 py-2.5 text-[10px] font-semibold text-indigo-200">Add environment</button></form>{environmentError&&<p role="alert" className="mt-2 text-[10px] text-rose-300">{environmentError}</p>}</div>
      <div className="mt-5 rounded-lg border border-amber-300/10 bg-amber-300/[0.04] p-3 text-[10px] leading-relaxed text-amber-200/70">Project settings are saved in the workspace API. Browser execution is not enabled yet.</div></div>}
    <div className="mb-6 grid gap-4 sm:grid-cols-3">{page.stats.map(([value,label])=><div key={label} className="panel rounded-2xl p-5"><div className="mb-4 text-[11px] text-slate-500">{label}</div><div className="text-2xl font-semibold tracking-tight">{value}</div><div className="mt-3 h-1 w-12 rounded-full bg-gradient-to-r from-indigo-400 to-teal-300"/></div>)}</div>
    <div className="panel overflow-hidden rounded-2xl"><div className="flex flex-col justify-between gap-3 border-b border-white/[0.07] p-5 sm:flex-row sm:items-center"><div><div className="text-sm font-semibold">{active}</div><div className="mt-1 text-[11px] text-slate-500">{loadingProjects ? "Loading…" : `${rows.length} records · ${mode} mode`}</div></div><input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Filter records..." className="w-full rounded-lg border border-white/10 bg-white/[0.025] px-3 py-2 text-[11px] text-slate-200 outline-none placeholder:text-slate-600 sm:w-56"/></div><div className="overflow-x-auto"><table className="w-full min-w-[650px] text-left"><thead><tr className="border-b border-white/[0.05] text-[9px] font-semibold uppercase tracking-[.15em] text-slate-600">{page.headers.map(h=><th key={h} className="px-5 py-3">{h}</th>)}</tr></thead><tbody>{rows.map(row=><tr key={row[0]} onClick={()=>active==="Projects"&&setSelectedProject(row[0])} className={active==="Projects"?"cursor-pointer border-b border-white/[0.045] last:border-0 hover:bg-white/[0.025]":"border-b border-white/[0.045] last:border-0 hover:bg-white/[0.025]"}><td className="px-5 py-4 text-[11px] font-medium text-slate-200">{row[0]}{active==="Projects"&&<span className="ml-2 text-indigo-300">↗</span>}</td>{row.slice(1).map((cell,i)=><td key={i} className="px-5 py-4 text-[11px] text-slate-400">{cell}</td>)}</tr>)}</tbody></table>{rows.length===0&&<div className="p-10 text-center text-xs text-slate-500">No records match your filter.</div>}</div></div>
    <div className="mt-5 flex justify-between text-[10px] text-slate-600"><span>{active==="Projects"?"Live workspace data · Browser execution not enabled":"Prototype data · Backend integration in progress"}</span><span>BrowserPilot · v0.1.0</span></div>
  </div>;
}



type SuiteTest = { id:string; title:string; status:string; current_version_id:string|null; current_version_number:number|null; versions:Array<{id:string;number:number;title:string}> };
type SuiteItem = { id:string; position:number; test_version_id:string; test_title:string; test_case_id:string; version_number:number };
type SuiteRecord = { id:string; title:string; description:string; project_name:string; items:SuiteItem[]; created_at:string; updated_at:string };

function TestSuitesScreen({workspaceId}:{workspaceId:string}) {
  const [projects,setProjects]=useState<AuthoringProject[]>([]);
  const [projectId,setProjectId]=useState("");
  const [tests,setTests]=useState<SuiteTest[]>([]);
  const [suites,setSuites]=useState<SuiteRecord[]>([]);
  const [selected,setSelected]=useState<SuiteRecord|null>(null);
  const [title,setTitle]=useState("");
  const [description,setDescription]=useState("");
  const [selectedVersions,setSelectedVersions]=useState<string[]>([]);
  const [creating,setCreating]=useState(false);
  const [loading,setLoading]=useState(true);
  const [saving,setSaving]=useState(false);
  const [error,setError]=useState("");
  const [notice,setNotice]=useState("");

  useEffect(()=>{
    let cancelled=false;
    fetch(`/api/backend/workspaces/${workspaceId}/projects/`)
      .then(async response=>{const data=await response.json();if(!response.ok)throw new Error(data.detail||"Could not load projects.");return Array.isArray(data)?data:(data.results||[]);})
      .then(items=>{if(!cancelled){const mapped=items.map((item:any)=>({id:item.id,name:item.name}));setProjects(mapped);setProjectId(current=>current&&mapped.some((p:AuthoringProject)=>p.id===current)?current:(mapped[0]?.id||""));}})
      .catch(err=>{if(!cancelled)setError(err.message||"Could not load projects.");})
      .finally(()=>{if(!cancelled)setLoading(false);});
    return()=>{cancelled=true;};
  },[workspaceId]);

  const loadProjectData=async(id:string)=>{
    if(!id){setTests([]);setSuites([]);setSelected(null);return;}
    const [testResponse,suiteResponse]=await Promise.all([
      fetch(`/api/backend/workspaces/${workspaceId}/projects/${id}/tests/`),
      fetch(`/api/backend/workspaces/${workspaceId}/projects/${id}/tests/suites/`)
    ]);
    const testData=await testResponse.json();const suiteData=await suiteResponse.json();
    if(!testResponse.ok)throw new Error(testData.detail||"Could not load test library.");
    if(!suiteResponse.ok)throw new Error(suiteData.detail||"Could not load test suites.");
    setTests(Array.isArray(testData)?testData:(testData.results||[]));
    const suiteItems=Array.isArray(suiteData)?suiteData:(suiteData.results||[]);
    setSuites(suiteItems);
    setSelected(current=>current?suiteItems.find((item:SuiteRecord)=>item.id===current.id)||null:null);
  };
  useEffect(()=>{let cancelled=false;setError("");void loadProjectData(projectId).catch(err=>{if(!cancelled)setError(err.message||"Could not load suite data.");});return()=>{cancelled=true;};},[workspaceId,projectId]);

  const startNew=()=>{setSelected(null);setCreating(true);setTitle("");setDescription("");setSelectedVersions([]);setError("");setNotice("");};
  const openSuite=(suite:SuiteRecord)=>{setSelected(suite);setCreating(false);setTitle(suite.title);setDescription(suite.description||"");setSelectedVersions(suite.items.map(item=>item.test_version_id));setError("");setNotice("");};
  const toggleVersion=(id:string)=>setSelectedVersions(current=>current.includes(id)?current.filter(value=>value!==id):[...current,id]);
  const saveSuite=async(event:React.FormEvent<HTMLFormElement>)=>{
    event.preventDefault();if(!projectId)return;
    setSaving(true);setError("");setNotice("");
    try{
      const response=await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/tests/suites/${selected&&!creating?selected.id+"/":""}`,{
        method:selected&&!creating?"PATCH":"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({title:title.trim(),description:description.trim(),test_version_ids:selectedVersions})
      });
      const data=await response.json();
      if(!response.ok)throw new Error(typeof data==="object"?JSON.stringify(data):"Could not save suite.");
      await loadProjectData(projectId);
      setSelected(data);setCreating(false);setNotice("Suite saved. Its test versions and execution order are now fixed.");
    }catch(err){setError(err instanceof Error?err.message:"Could not save suite.");}
    finally{setSaving(false);}
  };
  const deleteSuite=async()=>{
    if(!selected||!window.confirm("Delete this suite? Its test cases and published versions will not be deleted."))return;
    setSaving(true);setError("");setNotice("");
    try{const response=await fetch(`/api/backend/workspaces/${workspaceId}/projects/${projectId}/tests/suites/${selected.id}/`,{method:"DELETE"});if(!response.ok){const data=await response.json();throw new Error(data.detail||"Could not delete suite.");}setSelected(null);setCreating(false);setNotice("Suite deleted.");await loadProjectData(projectId);}
    catch(err){setError(err instanceof Error?err.message:"Could not delete suite.");}finally{setSaving(false);}
  };

  const publishedTests=tests.filter(test=>test.versions?.length&&test.status!=="archived");\n  const availableVersions=publishedTests.flatMap(test=>test.versions.map(version=>({id:version.id,number:version.number,title:version.title,testCaseId:test.id,testTitle:test.title})));
  return <div className="space-y-6">
    <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-end">
      <div><div className="mb-2 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[.2em] text-indigo-300"><Boxes size={13}/> Workspace / test orchestration</div><h1 className="text-3xl font-semibold tracking-tight text-gradient">Test suites</h1><p className="mt-2 max-w-2xl text-sm text-slate-500">Group published test versions into repeatable collections. The selected versions and their order stay stable when drafts change.</p></div>
      <div className="flex flex-wrap gap-2"><select aria-label="Project" value={projectId} onChange={event=>{setProjectId(event.target.value);setSelected(null);setCreating(false);}} className="rounded-lg border border-white/10 bg-[#0b1220] px-3 py-2.5 text-xs text-slate-200">{projects.map(project=><option key={project.id} value={project.id}>{project.name}</option>)}</select><button disabled={!projectId} onClick={startNew} className="flex items-center gap-2 rounded-lg bg-gradient-to-r from-indigo-500 to-indigo-400 px-4 py-2.5 text-xs font-semibold text-white disabled:opacity-40"><Plus size={14}/> New suite</button></div>
    </div>
    <div className="grid gap-3 sm:grid-cols-3"><div className="panel rounded-xl p-4"><div className="text-[10px] uppercase tracking-wider text-slate-500">Suites</div><div className="mt-2 text-2xl font-semibold">{suites.length}</div></div><div className="panel rounded-xl p-4"><div className="text-[10px] uppercase tracking-wider text-slate-500">Published tests available</div><div className="mt-2 text-2xl font-semibold">{publishedTests.length}</div></div><div className="panel rounded-xl p-4"><div className="text-[10px] uppercase tracking-wider text-slate-500">Tests in selected suite</div><div className="mt-2 text-2xl font-semibold">{selected?.items.length??selectedVersions.length}</div></div></div>
    {error&&<div role="alert" className="rounded-xl border border-rose-400/20 bg-rose-400/[0.06] px-4 py-3 text-xs text-rose-300">{error}</div>}
    {notice&&<div role="status" className="rounded-xl border border-emerald-400/20 bg-emerald-400/[0.06] px-4 py-3 text-xs text-emerald-300">{notice}</div>}
    {loading?<div className="panel rounded-2xl p-10 text-center text-sm text-slate-500">Loading projects…</div>:!projects.length?<div className="panel rounded-2xl p-10 text-center text-sm text-slate-500">Create a project before creating test suites.</div>:<div className="grid gap-5 xl:grid-cols-[0.8fr_1.2fr]">
      <div className="panel overflow-hidden rounded-2xl"><div className="border-b border-white/[0.07] px-5 py-4"><div className="text-sm font-semibold">Your suites</div><div className="mt-1 text-[10px] text-slate-500">{suites.length} in this project</div></div>
        {suites.length===0?<div className="px-5 py-12 text-center text-xs text-slate-500">No suites yet. Group published tests to create your first regression collection.</div>:suites.map(suite=><button key={suite.id} onClick={()=>openSuite(suite)} className={`block w-full border-b border-white/[0.05] px-5 py-4 text-left transition hover:bg-white/[0.035] ${selected?.id===suite.id?"bg-indigo-400/[0.08]":""}`}><div className="text-xs font-semibold text-slate-200">{suite.title}</div><div className="mt-1 line-clamp-2 text-[10px] text-slate-500">{suite.description||"No description"}</div><div className="mt-3 text-[9px] text-slate-600">{suite.items.length} tests · Updated {new Date(suite.updated_at).toLocaleDateString()}</div></button>)}
      </div>
      <div className="panel rounded-2xl p-5 md:p-6">
        {!creating&&!selected?<div className="flex min-h-[340px] flex-col items-center justify-center text-center"><div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-400/10 text-indigo-300"><Boxes size={21}/></div><div className="text-sm font-semibold">Build a repeatable test collection</div><p className="mt-2 max-w-sm text-xs leading-relaxed text-slate-500">Select a suite to review its ordered versions, or create a suite from tests that have been published in this project.</p></div>:<form onSubmit={saveSuite} className="space-y-5">
          <div className="flex items-center justify-between gap-3"><div><div className="text-sm font-semibold">{creating?"Create test suite":"Edit test suite"}</div><div className="mt-1 text-[10px] text-slate-500">Select published versions in the order you want them listed.</div></div>{selected&&!creating&&<button type="button" disabled={saving} onClick={()=>void deleteSuite()} className="rounded-lg border border-rose-300/20 px-3 py-2 text-[10px] text-rose-300 hover:bg-rose-300/5">Delete suite</button>}</div>
          <label className="block"><span className="mb-2 block text-[10px] font-medium text-slate-400">Suite name</span><input required maxLength={180} value={title} onChange={event=>setTitle(event.target.value)} placeholder="e.g. Odoo sales regression" className="w-full rounded-lg border border-white/10 bg-[#090f19] px-3 py-3 text-xs text-slate-200 outline-none focus:border-indigo-400/50"/></label>
          <label className="block"><span className="mb-2 block text-[10px] font-medium text-slate-400">Description</span><textarea rows={2} maxLength={1000} value={description} onChange={event=>setDescription(event.target.value)} placeholder="What should this collection validate?" className="w-full rounded-lg border border-white/10 bg-[#090f19] px-3 py-3 text-xs text-slate-200 outline-none focus:border-indigo-400/50"/></label>
          <div><div className="mb-2 flex items-center justify-between"><span className="text-[10px] font-medium text-slate-400">Published test versions</span><span className="text-[9px] text-slate-600">{selectedVersions.length} selected</span></div>
            {publishedTests.length===0?<div className="rounded-lg border border-dashed border-white/10 p-5 text-center text-[11px] text-slate-500">Publish at least one test in the Test library before adding it to a suite.</div>:<div className="max-h-[300px] space-y-2 overflow-y-auto">{availableVersions.map(version=><label key={version.id} className="flex cursor-pointer items-center gap-3 rounded-lg border border-white/[0.07] bg-white/[0.02] p-3 hover:bg-white/[0.04]"><input type="checkbox" checked={selectedVersions.includes(version.id)} onChange={()=>toggleVersion(version.id)} className="h-4 w-4 accent-indigo-400"/><span className="min-w-0 flex-1"><span className="block truncate text-xs text-slate-200">{version.testTitle}</span><span className="mt-1 block text-[9px] text-slate-500">Published v{version.number}</span></span>{selectedVersions.includes(version.id)&&<span className="text-[9px] text-indigo-300">#{selectedVersions.indexOf(version.id)+1}</span>}</label>)}</div>}
          </div>
          <div className="flex flex-wrap justify-between gap-2 border-t border-white/[0.07] pt-4"><button type="button" onClick={()=>{setCreating(false);setSelected(null);setError("");}} className="rounded-lg border border-white/10 px-4 py-2.5 text-[11px] text-slate-300">Cancel</button><button disabled={saving||!title.trim()} className="rounded-lg bg-indigo-400 px-4 py-2.5 text-[11px] font-semibold text-slate-950 disabled:opacity-50">{saving?"Saving…":creating?"Create suite":"Save changes"}</button></div>
        </form>}
        {selected&&!creating&&<div className="mt-5 border-t border-white/[0.07] pt-4"><div className="mb-3 text-[10px] font-semibold uppercase tracking-wider text-slate-500">Saved execution order</div><ol className="space-y-2">{selected.items.map(item=><li key={item.id} className="flex items-center gap-3 rounded-lg bg-white/[0.025] px-3 py-2.5"><span className="flex h-6 w-6 items-center justify-center rounded-md bg-indigo-400/10 text-[10px] text-indigo-200">{item.position}</span><span className="min-w-0 flex-1 truncate text-xs text-slate-200">{item.test_title}</span><span className="text-[9px] text-slate-500">v{item.version_number}</span></li>)}</ol><p className="mt-3 text-[10px] leading-relaxed text-slate-600">Suite creation and editing are available now. Sequential suite execution will be added as a separate feature so a suite cannot appear runnable before the worker supports it.</p></div>}
      </div>
    </div>}
  </div>;
}

type HistoryRun = {
  id: string; status: "queued" | "running" | "passed" | "failed" | "cancelled";
  test_title: string; version_number: number; project_name: string;
  environment_name: string | null; created_at: string; started_at: string | null;
  finished_at: string | null; error_message: string;
  result: { duration_ms?: number; steps?: Array<{step_id:string;action:string;status:string;duration_ms?:number;error?:string;artifact?:string;failure_screenshot?:string}>; artifact_names?: string[] };
};
type HistoryProject = {id:string;name:string};

function ExecutionHistoryScreen({workspaceId}:{workspaceId:string}) {
  const [runs,setRuns]=useState<HistoryRun[]>([]);
  const [projects,setProjects]=useState<HistoryProject[]>([]);
  const [filter,setFilter]=useState("all");
  const [projectFilter,setProjectFilter]=useState("all");
  const [selected,setSelected]=useState<HistoryRun|null>(null);
  const [loading,setLoading]=useState(true);
  const [error,setError]=useState("");
  const [refreshing,setRefreshing]=useState(false);

  const load=async (quiet=false)=>{
    if(!workspaceId)return;
    if(quiet)setRefreshing(true);else setLoading(true);
    try{
      const projectResponse=await fetch(`/api/backend/workspaces/${workspaceId}/projects/`);
      const projectData=await projectResponse.json();
      if(!projectResponse.ok)throw new Error(projectData.detail||"Could not load projects.");
      const projectItems:HistoryProject[]=Array.isArray(projectData)?projectData:(projectData.results||[]);
      setProjects(projectItems);
      const responses=await Promise.all(projectItems.map(async project=>{
        const response=await fetch(`/api/backend/workspaces/${workspaceId}/projects/${project.id}/runs/`);
        const data=await response.json();
        if(!response.ok)throw new Error(data.detail||`Could not load executions for ${project.name}.`);
        const items=Array.isArray(data)?data:(data.results||[]);
        return items.map((run:HistoryRun)=>({...run,project_name:run.project_name||project.name}));
      }));
      const combined=responses.flat().sort((a,b)=>new Date(b.created_at).getTime()-new Date(a.created_at).getTime());
      setRuns(combined);
      setSelected(current=>current?combined.find(run=>run.id===current.id)||null:null);
      setError("");
    }catch(err){setError(err instanceof Error?err.message:"Could not load execution history.");}
    finally{setLoading(false);setRefreshing(false);}
  };
  useEffect(()=>{void load();},[workspaceId]);
  useEffect(()=>{
    if(!runs.some(run=>run.status==="queued"||run.status==="running"))return;
    const timer=window.setInterval(()=>void load(true),4000);
    return()=>window.clearInterval(timer);
  },[workspaceId,runs]);

  const visible=runs.filter(run=>(filter==="all"||run.status===filter)&&(projectFilter==="all"||projects.find(project=>project.name===run.project_name)?.id===projectFilter));
  const duration=(ms?:number)=>ms==null?"—":ms<1000?`${ms} ms`:`${(ms/1000).toFixed(1)} s`;
  const artifactUrl=(run:HistoryRun,name:string)=>`/api/backend/workspaces/${workspaceId}/projects/${projects.find(project=>project.name===run.project_name)?.id}/runs/${run.id}/artifacts/${encodeURIComponent(name)}/`;
  const statusClass=(status:string)=>status==="passed"?"bg-emerald-400/10 text-emerald-300":status==="failed"?"bg-rose-400/10 text-rose-300":status==="running"?"bg-sky-400/10 text-sky-300":status==="queued"?"bg-amber-400/10 text-amber-300":"bg-slate-400/10 text-slate-300";

  return <div className="space-y-6">
    <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-end">
      <div><div className="mb-2 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[.2em] text-indigo-300"><Activity size={13}/> Operations / history</div><h1 className="text-3xl font-semibold tracking-tight text-gradient">Executions</h1><p className="mt-2 max-w-2xl text-sm text-slate-500">Review real browser runs, inspect step outcomes and open captured evidence.</p></div>
      <button onClick={()=>void load(true)} disabled={refreshing} className="rounded-lg border border-white/10 px-4 py-2.5 text-xs text-slate-300 hover:bg-white/5 disabled:opacity-50">{refreshing?"Refreshing…":"Refresh history"}</button>
    </div>
    <div className="grid gap-3 sm:grid-cols-4">
      {([["Total",runs.length],["Passed",runs.filter(r=>r.status==="passed").length],["Failed",runs.filter(r=>r.status==="failed").length],["In progress",runs.filter(r=>r.status==="queued"||r.status==="running").length]] as [string,number][]).map(([label,value])=><div key={label} className="panel rounded-xl p-4"><div className="text-[10px] uppercase tracking-wider text-slate-500">{label}</div><div className="mt-2 text-2xl font-semibold tabular-nums">{value}</div></div>)}
    </div>
    {error&&<div role="alert" className="rounded-xl border border-rose-400/20 bg-rose-400/[0.06] px-4 py-3 text-xs text-rose-300">{error}</div>}
    <div className="panel overflow-hidden rounded-2xl">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/[0.07] p-4">
        <div className="text-sm font-semibold">Run history <span className="ml-2 text-[10px] font-normal text-slate-500">{visible.length} results</span></div>
        <div className="flex flex-wrap gap-2">
          <select aria-label="Filter by status" value={filter} onChange={e=>setFilter(e.target.value)} className="rounded-lg border border-white/10 bg-[#0b1220] px-3 py-2 text-xs text-slate-200"><option value="all">All statuses</option>{["queued","running","passed","failed","cancelled"].map(s=><option key={s} value={s}>{s}</option>)}</select>
          <select aria-label="Filter by project" value={projectFilter} onChange={e=>setProjectFilter(e.target.value)} className="rounded-lg border border-white/10 bg-[#0b1220] px-3 py-2 text-xs text-slate-200"><option value="all">All projects</option>{projects.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select>
        </div>
      </div>
      {loading?<div className="p-12 text-center text-xs text-slate-500">Loading execution history…</div>:visible.length===0?<div className="p-12 text-center"><Activity size={22} className="mx-auto mb-3 text-slate-600"/><div className="text-sm font-semibold">No executions found</div><p className="mt-2 text-xs text-slate-500">Run a published test from the Test library and it will appear here.</p></div>:
      <div className="overflow-x-auto"><table className="w-full min-w-[720px] text-left"><thead><tr className="border-b border-white/[0.05] text-[9px] uppercase tracking-[.15em] text-slate-600"><th className="px-5 py-3">Test</th><th className="px-5 py-3">Project / environment</th><th className="px-5 py-3">Started</th><th className="px-5 py-3">Duration</th><th className="px-5 py-3">Status</th></tr></thead><tbody>{visible.map(run=><tr key={run.id} onClick={()=>setSelected(run)} className={`cursor-pointer border-b border-white/[.045] last:border-0 hover:bg-white/[.03] ${selected?.id===run.id?"bg-indigo-400/[.06]":""}`}><td className="px-5 py-4"><div className="text-xs font-semibold text-slate-200">{run.test_title} <span className="text-slate-500">v{run.version_number}</span></div><div className="mt-1 text-[10px] text-slate-600">{run.id.slice(0,8)}</div></td><td className="px-5 py-4"><div className="text-[11px] text-slate-300">{run.project_name}</div><div className="mt-1 text-[10px] text-slate-600">{run.environment_name||"Default environment"}</div></td><td className="px-5 py-4 text-[10px] text-slate-400">{new Date(run.created_at).toLocaleString()}</td><td className="px-5 py-4 text-[10px] tabular-nums text-slate-400">{duration(run.result?.duration_ms)}</td><td className="px-5 py-4"><span className={`rounded-full px-2.5 py-1 text-[9px] capitalize ${statusClass(run.status)}`}>{run.status}</span></td></tr>)}</tbody></table></div>}
    </div>
    {selected&&<div className="panel rounded-2xl p-5">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3"><div><div className="text-sm font-semibold">{selected.test_title} · v{selected.version_number}</div><div className="mt-1 text-[10px] text-slate-500">{selected.project_name} · {selected.environment_name||"Default environment"}</div></div><button onClick={()=>setSelected(null)} className="rounded-lg border border-white/10 px-3 py-1.5 text-[10px] text-slate-300">Close details</button></div>
      {selected.error_message&&<div role="alert" className="mb-4 rounded-lg border border-rose-400/20 bg-rose-400/[0.05] p-3 text-xs text-rose-300">{selected.error_message}</div>}
      <div className="space-y-2">{(selected.result?.steps||[]).map((step,index)=><div key={step.step_id||index} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-white/[.06] bg-white/[.02] px-3 py-3"><div><div className="text-xs text-slate-200">{step.step_id} <span className="ml-2 text-[10px] text-slate-500">{step.action}</span></div>{step.error&&<div className="mt-1 text-[10px] text-rose-300">{step.error}</div>}</div><div className="flex items-center gap-3 text-[10px] text-slate-500"><span>{duration(step.duration_ms)}</span><span className={step.status==="passed"?"text-emerald-300":step.status==="failed"?"text-rose-300":"text-slate-400"}>{step.status}</span></div></div>)}</div>
      {(selected.result?.artifact_names||[]).length>0&&<div className="mt-5 border-t border-white/[.07] pt-4"><div className="mb-3 text-[10px] font-semibold uppercase tracking-wider text-slate-500">Captured evidence</div><div className="flex flex-wrap gap-2">{selected.result.artifact_names?.map(name=><a key={name} href={artifactUrl(selected,name)} target="_blank" rel="noreferrer" className="rounded-lg border border-indigo-300/20 px-3 py-2 text-[10px] text-indigo-200 hover:bg-indigo-300/5">{name}</a>)}</div>{selected.result.artifact_names?.includes("execution.webm")&&<video controls preload="metadata" className="mt-4 max-h-[420px] w-full rounded-xl border border-white/10 bg-black" src={artifactUrl(selected,"execution.webm")}/>}</div>}
    </div>}
  </div>;
}

function Dashboard() {
  const [active, setActive] = useState("Overview");
  const [mode, setMode] = useState<"Developer" | "Business">("Developer");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [workspaces, setWorkspaces] = useState<{id:string;name:string;role:string}[]>([]);
  const [workspaceId, setWorkspaceId] = useState("");
  const [workspaceName, setWorkspaceName] = useState("");
  const [workspaceLoading, setWorkspaceLoading] = useState(true);
  const [workspaceError, setWorkspaceError] = useState("");
  const [user, setUser] = useState<{username:string;email:string}>({username:"",email:""});
  useEffect(() => {
    let cancelled = false;
    Promise.all([fetch("/api/backend/workspaces"), fetch("/api/backend/auth/me")]).then(async ([wr, ur]) => {
      if (wr.status === 401 || ur.status === 401) { await fetch("/api/auth/logout", {method:"POST"}); window.location.reload(); return; }
      const wd = await wr.json(); const ud = await ur.json();
      if (!wr.ok) throw new Error(wd.detail || "Could not load workspaces.");
      const items = Array.isArray(wd) ? wd : (wd.results || []);
      if (!cancelled) { setWorkspaces(items); setWorkspaceId(items[0]?.id || ""); setUser({username:ud.username || "",email:ud.email || ""}); }
    }).catch(error => { if (!cancelled) setWorkspaceError(error.message || "Could not connect to the API."); }).finally(() => { if (!cancelled) setWorkspaceLoading(false); });
    return () => { cancelled = true; };
  }, []);
  const createWorkspace = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault(); setWorkspaceError("");
    const response = await fetch("/api/backend/workspaces", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name:workspaceName.trim()})});
    const data = await response.json();
    if (!response.ok) { setWorkspaceError(data.name?.[0] || data.detail || "Workspace could not be created."); return; }
    setWorkspaces(current => [...current, data]); setWorkspaceId(data.id); setWorkspaceName("");
  };
  const logout = async () => { await fetch("/api/auth/logout", {method:"POST"}); window.location.reload(); };

  return (
    <main className="min-h-screen text-slate-100">
      <div className="flex min-h-screen">
        <aside className={`fixed inset-y-0 left-0 z-40 flex w-[258px] flex-col border-r border-white/[0.07] bg-[#0b101a]/95 px-4 py-5 backdrop-blur-xl transition-transform lg:static lg:translate-x-0 ${mobileOpen ? "translate-x-0" : "-translate-x-full"}`}>
          <div className="mb-9 flex items-center gap-3 px-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-400 via-indigo-500 to-teal-300 text-[#08101b] shadow-glow">
              <Command size={21} strokeWidth={2.5} />
            </div>
            <div>
              <div className="text-[17px] font-semibold tracking-tight">BrowserPilot</div>
              <div className="text-[10px] font-medium uppercase tracking-[.2em] text-slate-500">Intelligent QA platform</div>
            </div>
          </div>

          <button className="mb-6 flex items-center gap-3 rounded-xl border border-white/[0.09] bg-white/[0.035] p-3 text-left transition hover:bg-white/[0.07]">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-400/15 text-indigo-300"><BriefcaseBusiness size={17}/></div>
            <div className="min-w-0 flex-1">
              <div className="truncate text-xs font-semibold">BC Labs Workspace</div>
              <div className="mt-0.5 text-[11px] text-slate-500">{workspaces.find(w=>w.id===workspaceId)?.role || "Workspace"} workspace</div>
            </div>
            <ChevronDown size={15} className="text-slate-500"/>
          </button>

          <div className="mb-2 flex items-center justify-between px-2">
            <span className="text-[10px] font-semibold uppercase tracking-[.19em] text-slate-600">Workspace mode</span>
          </div>
          <div className="mb-7 grid grid-cols-2 rounded-xl border border-white/[0.08] bg-black/20 p-1">
            <button onClick={() => setMode("Developer")} className={`flex items-center justify-center gap-1.5 rounded-lg py-2 text-[11px] font-semibold transition ${mode === "Developer" ? "bg-[#222d42] text-white shadow" : "text-slate-500 hover:text-slate-300"}`}><TerminalSquare size={13}/> Developer</button>
            <button onClick={() => setMode("Business")} className={`flex items-center justify-center gap-1.5 rounded-lg py-2 text-[11px] font-semibold transition ${mode === "Business" ? "bg-[#222d42] text-white shadow" : "text-slate-500 hover:text-slate-300"}`}><BriefcaseBusiness size={13}/> Business</button>
          </div>

          <nav className="flex-1 space-y-7">
            {nav.map((group) => (
              <div key={group.label}>
                <div className="mb-2 px-2 text-[10px] font-semibold uppercase tracking-[.19em] text-slate-600">{group.label}</div>
                <div className="space-y-1">
                  {group.items.map((item) => {
                    const Icon = item.icon;
                    const selected = active === item.name;
                    return <button key={item.name} onClick={() => setActive(item.name)} className={`group flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-[12px] transition ${selected ? "bg-indigo-400/10 font-semibold text-indigo-200 ring-1 ring-inset ring-indigo-300/10" : "text-slate-400 hover:bg-white/[0.04] hover:text-slate-200"}`}>
                      <Icon size={16} className={selected ? "text-indigo-300" : "text-slate-500 group-hover:text-slate-300"}/>
                      <span className="flex-1">{item.name}</span>
                      {"count" in item && <span className="rounded-md bg-indigo-400/15 px-1.5 py-0.5 text-[10px] text-indigo-200">{item.count}</span>}
                    </button>;
                  })}
                </div>
              </div>
            ))}
          </nav>

          <div className="rounded-xl border border-indigo-300/10 bg-gradient-to-br from-indigo-500/10 to-teal-400/[0.04] p-3">
            <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-indigo-200"><Sparkles size={14}/> AI workspace</div>
            <p className="mb-3 text-[11px] leading-relaxed text-slate-500">Connect a model provider to generate tests and investigate failures.</p>
            <button onClick={() => setActive("AI configuration")} className="text-[11px] font-semibold text-indigo-300 hover:text-indigo-200">Configure AI <span aria-hidden>→</span></button>
          </div>
          <div className="mt-4 flex items-center gap-2 border-t border-white/[0.07] pt-4">
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-gradient-to-br from-teal-300 to-indigo-400 text-[11px] font-bold text-slate-950">BC</div>
            <div className="min-w-0 flex-1"><div className="text-xs font-medium">Workspace admin</div><div className="text-[10px] text-slate-500">BC Labs</div></div>
            <MoreHorizontal size={17} className="text-slate-500"/>
          </div>
        </aside>

        {mobileOpen && <button aria-label="Close navigation" onClick={() => setMobileOpen(false)} className="fixed inset-0 z-30 bg-black/60 lg:hidden"/>}

        <section className="min-w-0 flex-1">
          <header className="sticky top-0 z-20 flex h-[70px] items-center justify-between border-b border-white/[0.07] bg-[#080c14]/75 px-5 backdrop-blur-xl md:px-8">
            <div className="flex items-center gap-3">
              <button aria-label="Open navigation" onClick={() => setMobileOpen(!mobileOpen)} className="rounded-lg p-2 text-slate-400 hover:bg-white/5 lg:hidden"><Menu size={18}/></button>
              <div className="hidden items-center gap-2 text-xs text-slate-500 sm:flex"><select aria-label="Current workspace" value={workspaceId} onChange={e=>setWorkspaceId(e.target.value)} className="max-w-[190px] bg-transparent text-xs text-slate-300 outline-none">{workspaces.map(w=><option key={w.id} value={w.id} className="bg-slate-900">{w.name}</option>)}</select><span>/</span><span className="text-slate-200">{active}</span></div>
              <div className="text-sm font-semibold sm:hidden">{active}</div>
            </div>
            <div className="flex items-center gap-2 md:gap-4">
              <div className="hidden h-9 w-64 items-center gap-2 rounded-lg border border-white/[0.08] bg-white/[0.025] px-3 md:flex"><Search size={14} className="text-slate-500"/><span className="flex-1 text-[11px] text-slate-600">Search anything...</span><kbd className="rounded border border-white/10 px-1.5 py-0.5 text-[9px] text-slate-500">⌘ K</kbd></div>
              <button aria-label="Help" className="hidden rounded-lg p-2 text-slate-500 hover:bg-white/5 hover:text-slate-200 sm:block"><CircleHelp size={17}/></button>
              <button aria-label="Notifications" className="relative rounded-lg p-2 text-slate-400 hover:bg-white/5"><Bell size={17}/><span className="absolute right-1.5 top-1.5 h-1.5 w-1.5 rounded-full bg-indigo-400"/></button>
              <div className="hidden h-7 w-px bg-white/10 sm:block"/>
              <div className="flex items-center gap-2"><div className="hidden text-right sm:block"><div className="text-[11px] text-slate-200">{user.username || "User"}</div><button onClick={logout} className="text-[10px] text-indigo-300 hover:text-indigo-200">Sign out</button></div><div className="flex h-7 w-7 items-center justify-center rounded-full bg-gradient-to-br from-teal-300 to-indigo-400 text-[10px] font-bold text-slate-950">{(user.username || "U").slice(0,1).toUpperCase()}</div></div>
            </div>
          </header>

          <div className="mx-auto max-w-[1500px] px-5 py-8 md:px-8 md:py-10">
{workspaceLoading ? <div className="panel rounded-2xl p-8 text-sm text-slate-400">Loading your workspace…</div> : !workspaceId ? <div className="mx-auto max-w-xl panel rounded-2xl p-7"><div className="mb-2 text-lg font-semibold">Create your first workspace</div><p className="mb-5 text-sm text-slate-500">A workspace keeps your projects, team members and test assets together.</p><form onSubmit={createWorkspace} className="space-y-3"><input required maxLength={120} value={workspaceName} onChange={e=>setWorkspaceName(e.target.value)} placeholder="e.g. BC Labs" className="w-full rounded-lg border border-white/10 bg-[#090f19] px-3 py-3 text-sm outline-none focus:border-indigo-400/50"/>{workspaceError&&<p role="alert" className="text-xs text-rose-300">{workspaceError}</p>}<button className="rounded-lg bg-indigo-400 px-4 py-2.5 text-xs font-semibold text-slate-950">Create workspace</button></form></div> : active === "Overview" ? (<> 
            <div className="mb-8 flex flex-col justify-between gap-5 xl:flex-row xl:items-end">
              <div>
                <div className="mb-3 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[.2em] text-indigo-300"><span className="h-1.5 w-1.5 rounded-full bg-teal-300 shadow-[0_0_10px_#6ee7c1]"/> Your quality command centre</div>
                <h1 className="text-3xl font-semibold tracking-tight text-gradient md:text-[38px]">Good morning, Brandon.</h1>
                <p className="mt-2 max-w-xl text-sm text-slate-500">Here&apos;s what&apos;s happening across your applications and test environments.</p>
              </div>
              <div className="flex flex-wrap gap-2">
                <button className="flex items-center gap-2 rounded-lg border border-white/10 bg-white/[0.035] px-4 py-2.5 text-xs font-semibold text-slate-300 transition hover:bg-white/[0.07]"><Plus size={15}/> New project</button>
                <button className="flex items-center gap-2 rounded-lg bg-gradient-to-r from-indigo-500 to-indigo-400 px-4 py-2.5 text-xs font-semibold text-white shadow-glow transition hover:brightness-110"><Play size={13} fill="currentColor"/> Create a test</button>
              </div>
            </div>

            <div className="mb-7 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {[
                { label: "Total test cases", value: "248", change: "+12 this week", icon: FlaskConical, color: "text-indigo-300", bg: "bg-indigo-400/10", trend: "up" },
                { label: "Pass rate", value: "96.8%", change: "+2.4% vs last week", icon: ShieldCheck, color: "text-emerald-300", bg: "bg-emerald-400/10", trend: "up" },
                { label: "Active executions", value: "03", change: "2 remote · 1 local", icon: Activity, color: "text-sky-300", bg: "bg-sky-400/10", trend: "live" },
                { label: "Connected projects", value: "12", change: "Across 4 environments", icon: GitBranch, color: "text-amber-300", bg: "bg-amber-400/10", trend: "steady" },
              ].map((stat) => {
                const Icon = stat.icon;
                return <div key={stat.label} className="panel group rounded-2xl p-5 transition duration-300 hover:-translate-y-0.5 hover:border-white/20">
                  <div className="mb-5 flex items-center justify-between"><div className={`flex h-9 w-9 items-center justify-center rounded-xl ${stat.bg} ${stat.color}`}><Icon size={17}/></div><MoreHorizontal size={17} className="text-slate-600"/></div>
                  <div className="text-[11px] font-medium text-slate-500">{stat.label}</div>
                  <div className="mt-1 flex items-end justify-between"><div className="text-[29px] font-semibold tracking-tight">{stat.value}</div><span className="mb-1 text-[10px] text-slate-500">{stat.change}</span></div>
                </div>;
              })}
            </div>

            <div className="mb-7 grid gap-4 xl:grid-cols-[1.55fr_1fr]">
              <div className="panel subtle-grid overflow-hidden rounded-2xl p-5 md:p-6">
                <div className="mb-6 flex items-start justify-between">
                  <div><div className="text-sm font-semibold">Execution activity</div><div className="mt-1 text-[11px] text-slate-500">Test runs over the last 7 days</div></div>
                  <button className="rounded-lg border border-white/[0.08] bg-white/[0.025] px-3 py-1.5 text-[10px] text-slate-400">Last 7 days <ChevronDown size={12} className="ml-1 inline"/></button>
                </div>
                <div className="flex h-[178px] items-end gap-3 border-b border-white/[0.07] px-1 pb-3">
                  {[
                    [42,18,12],[58,22,10],[48,30,14],[72,16,8],[62,24,12],[84,12,5],[70,20,9]
                  ].map((day, i) => <div key={i} className="flex h-full flex-1 items-end justify-center gap-[3px]">
                    <div className="w-full max-w-[19px] rounded-t-sm bg-indigo-400/80 transition hover:bg-indigo-300" style={{height: day[0] + "%"}}/>
                    <div className="w-full max-w-[19px] rounded-t-sm bg-emerald-300/70" style={{height: day[1] + "%"}}/>
                    <div className="w-full max-w-[19px] rounded-t-sm bg-rose-400/65" style={{height: day[2] + "%"}}/>
                  </div>)}
                </div>
                <div className="mt-3 flex justify-between px-1 text-[9px] text-slate-600"><span>Mon</span><span>Tue</span><span>Wed</span><span>Thu</span><span>Fri</span><span>Sat</span><span>Sun</span></div>
                <div className="mt-5 flex flex-wrap gap-5 text-[10px] text-slate-500"><span className="flex items-center gap-2"><i className="h-2 w-2 rounded-sm bg-indigo-400"/> Passed</span><span className="flex items-center gap-2"><i className="h-2 w-2 rounded-sm bg-emerald-300"/> Running</span><span className="flex items-center gap-2"><i className="h-2 w-2 rounded-sm bg-rose-400"/> Failed</span></div>
              </div>

              <div className="panel relative overflow-hidden rounded-2xl p-5 md:p-6">
                <div className="absolute -right-12 -top-12 h-40 w-40 rounded-full bg-indigo-500/10 blur-3xl"/>
                <div className="relative mb-5 flex items-center justify-between"><div><div className="text-sm font-semibold">AI test assistant</div><div className="mt-1 text-[11px] text-slate-500">Your intelligent testing partner</div></div><div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-400/10 text-indigo-300"><Sparkles size={17}/></div></div>
                <div className="relative rounded-xl border border-indigo-300/10 bg-indigo-400/[0.055] p-4">
                  <div className="mb-2 flex items-center gap-2 text-[11px] font-semibold text-indigo-200"><Bot size={14}/> Ready when you are</div>
                  <p className="text-xs leading-relaxed text-slate-400">Describe a workflow in plain English and let BrowserPilot turn it into an executable test.</p>
                  <div className="mt-4 rounded-lg border border-white/[0.08] bg-[#0a101b]/80 p-3 text-[11px] text-slate-500">e.g. Test the complete sales order process...</div>
                  <button className="mt-3 flex w-full items-center justify-center gap-2 rounded-lg bg-indigo-400/15 py-2.5 text-[11px] font-semibold text-indigo-200 transition hover:bg-indigo-400/25"><Sparkles size={13}/> Generate test with AI</button>
                </div>
                <div className="relative mt-4 flex items-center justify-between text-[10px]"><span className="flex items-center gap-1.5 text-slate-500"><span className="h-1.5 w-1.5 rounded-full bg-amber-300"/> AI provider not configured</span><button className="font-semibold text-indigo-300 hover:text-indigo-200">Configure →</button></div>
              </div>
            </div>

            <div className="panel overflow-hidden rounded-2xl">
              <div className="flex flex-col justify-between gap-3 border-b border-white/[0.07] px-5 py-5 sm:flex-row sm:items-center md:px-6">
                <div><div className="text-sm font-semibold">Recent executions</div><div className="mt-1 text-[11px] text-slate-500">A live view of your latest test activity</div></div>
                <button className="text-left text-[11px] font-semibold text-indigo-300 hover:text-indigo-200 sm:text-right">View all executions →</button>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[620px] text-left">
                  <thead><tr className="border-b border-white/[0.05] text-[9px] font-semibold uppercase tracking-[.15em] text-slate-600"><th className="px-6 py-3">Test / workflow</th><th className="px-4 py-3">Project</th><th className="px-4 py-3">Started</th><th className="px-4 py-3">Duration</th><th className="px-6 py-3 text-right">Status</th></tr></thead>
                  <tbody>{runs.map((run) => <tr key={run.name} className="border-b border-white/[0.045] last:border-0 transition hover:bg-white/[0.02]">
                    <td className="px-6 py-4"><div className="text-xs font-medium text-slate-200">{run.name}</div><div className="mt-1 text-[10px] text-slate-600">Run ID · BP-2026-00{runs.indexOf(run)+1}</div></td>
                    <td className="px-4 py-4 text-[11px] text-slate-400">{run.project}</td><td className="px-4 py-4 text-[11px] text-slate-500">{run.time}</td><td className="px-4 py-4 font-mono text-[10px] text-slate-500">{run.duration}</td>
                    <td className="px-6 py-4 text-right"><span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[10px] font-medium ${run.status === "Passed" ? "bg-emerald-400/10 text-emerald-300" : run.status === "Running" ? "bg-sky-400/10 text-sky-300" : "bg-rose-400/10 text-rose-300"}`}>{run.status === "Passed" ? <CheckCircle2 size={11}/> : run.status === "Running" ? <Activity size={11}/> : <XCircle size={11}/>} {run.status}</span></td>
                  </tr>)}</tbody>
                </table>
              </div>
            </div>

            <footer className="mt-7 flex flex-col justify-between gap-2 text-[10px] text-slate-600 sm:flex-row"><span>BrowserPilot · Intelligent browser testing</span><span className="flex items-center gap-3"><span className="flex items-center gap-1.5"><span className="h-1.5 w-1.5 rounded-full bg-amber-300"/> Demo interface · Backend not connected</span><span>v0.1.0</span></span></footer>
</>) : active === "Executions" ? <ExecutionHistoryScreen workspaceId={workspaceId} /> : active === "Test suites" ? <TestSuitesScreen workspaceId={workspaceId} /> : active === "Test library" ? <TestLibraryScreen workspaceId={workspaceId} /> : active === "AI assistant" ? <AIPlannerScreen workspaceId={workspaceId} /> : <WorkspaceScreen active={active} mode={mode} workspaceId={workspaceId} />}

          </div>
        </section>
      </div>
    </main>
  );
}


function AuthGate({ children }: { children: React.ReactNode }) {
  const [checking, setChecking] = useState(true);
  const [authenticated, setAuthenticated] = useState(false);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  useEffect(() => {
    fetch("/api/backend/auth/me").then(response => setAuthenticated(response.ok)).catch(() => setAuthenticated(false)).finally(() => setChecking(false));
  }, []);
  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault(); setError(""); setSubmitting(true);
    try {
      const response = await fetch("/api/auth/login", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({username,password})});
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Sign in failed.");
      setAuthenticated(true);
    } catch (err) { setError(err instanceof Error ? err.message : "Sign in failed."); }
    finally { setSubmitting(false); }
  };
  if (checking) return <main className="flex min-h-screen items-center justify-center text-sm text-slate-400">Securing your BrowserPilot session…</main>;
  if (authenticated) return <>{children}</>;
  return <main className="relative flex min-h-screen items-center justify-center overflow-hidden px-5 py-12 text-slate-100"><div className="pointer-events-none absolute -left-24 top-0 h-96 w-96 rounded-full bg-indigo-500/10 blur-3xl"/><div className="pointer-events-none absolute -right-24 bottom-0 h-96 w-96 rounded-full bg-teal-400/[0.07] blur-3xl"/><div className="panel relative w-full max-w-md rounded-3xl p-8 shadow-2xl"><div className="mb-8 flex items-center gap-3"><div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-400 via-indigo-500 to-teal-300 text-[#08101b]"><Command size={22}/></div><div><div className="text-lg font-semibold">BrowserPilot</div><div className="text-[10px] uppercase tracking-[.2em] text-slate-500">BC Labs · Intelligent testing</div></div></div><div className="mb-6"><h1 className="text-2xl font-semibold tracking-tight">Welcome back.</h1><p className="mt-2 text-sm text-slate-500">Sign in to access your testing workspace.</p></div><form onSubmit={submit} className="space-y-4"><label className="block"><span className="mb-2 block text-xs font-medium text-slate-300">Username</span><input autoComplete="username" required value={username} onChange={e=>setUsername(e.target.value)} className="w-full rounded-lg border border-white/10 bg-[#090f19] px-3 py-3 text-sm outline-none focus:border-indigo-400/50"/></label><label className="block"><span className="mb-2 block text-xs font-medium text-slate-300">Password</span><input type="password" autoComplete="current-password" required value={password} onChange={e=>setPassword(e.target.value)} className="w-full rounded-lg border border-white/10 bg-[#090f19] px-3 py-3 text-sm outline-none focus:border-indigo-400/50"/></label>{error&&<div role="alert" className="rounded-lg border border-rose-400/20 bg-rose-400/[0.06] p-3 text-xs text-rose-300">{error}</div>}<button disabled={submitting} className="flex w-full items-center justify-center rounded-lg bg-gradient-to-r from-indigo-500 to-indigo-400 py-3 text-sm font-semibold text-white shadow-glow disabled:opacity-60">{submitting?"Signing in…":"Sign in"}</button></form><p className="mt-6 text-center text-[10px] leading-relaxed text-slate-600">Accounts are provisioned by your BrowserPilot administrator.</p></div></main>;
}

export default function Home() {
  return <AuthGate><Dashboard /></AuthGate>;
}
