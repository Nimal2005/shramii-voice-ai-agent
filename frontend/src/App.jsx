import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  LayoutDashboard, Cpu, PhoneCall, Calendar, UserCheck, Wrench,
  ListOrdered, AlertTriangle, MessageSquare, BookOpen, FlaskConical, Settings
} from "lucide-react";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip } from "recharts";
import AiOrbCanvas from "./three/AiOrbCanvas";
import { api } from "./services/api";

const NAV_ITEMS = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "agents", label: "AI Agents", icon: Cpu },
  { id: "simulation", label: "Call Simulation", icon: PhoneCall },
  { id: "appointments", label: "Customer Appointments", icon: Calendar },
  { id: "details", label: "Customer Details", icon: UserCheck },
  { id: "schedule", label: "Technician Schedule", icon: Wrench },
  { id: "waitlist", label: "Waiting List", icon: ListOrdered },
  { id: "handoffs", label: "Human Handoff", icon: AlertTriangle },
  { id: "logs", label: "Conversation Logs", icon: MessageSquare },
  { id: "kb", label: "Knowledge Base", icon: BookOpen },
  { id: "tests", label: "Test Results", icon: FlaskConical },
  { id: "settings", label: "Settings", icon: Settings },
];

export default function App() {
  const [tab, setTab] = useState("overview");
  const [overview, setOverview] = useState(null);
  const [customers, setCustomers] = useState([]);
  const [appointments, setAppointments] = useState([]);
  const [schedule, setSchedule] = useState([]);
  const [waitlist, setWaitlist] = useState([]);
  const [handoffs, setHandoffs] = useState([]);
  const [executions, setExecutions] = useState([]);
  const [ragDocs, setRagDocs] = useState([]);
  const [testResults, setTestResults] = useState([]);
  const [priorityFilter, setPriorityFilter] = useState("ALL");

  // Call simulation state
  const [selectedCustomer, setSelectedCustomer] = useState("CUST001");
  const [keypad, setKeypad] = useState("1");
  const [message, setMessage] = useState("");
  const [simResult, setSimResult] = useState(null);
  const [activeAgent, setActiveAgent] = useState(null);

  // RAG tester state
  const [ragQuestion, setRagQuestion] = useState("How much will the repair cost?");
  const [ragAnswer, setRagAnswer] = useState(null);

  const loadAll = async () => {
    try {
      const [ov, cu, ap, sc, wl, ho, ex, kb] = await Promise.all([
        api.getOverview(), api.getCustomers(), api.getAppointments(),
        api.getSchedule(), api.getWaitingList(), api.getHandoffs(priorityFilter),
        api.getExecutions(), api.getRagDocs(),
      ]);
      setOverview(ov); setCustomers(cu); setAppointments(ap);
      setSchedule(sc); setWaitlist(wl); setHandoffs(ho);
      setExecutions(ex); setRagDocs(kb);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => { loadAll(); }, [priorityFilter]);

  const executeSimulation = async (noAnswer = false) => {
    setActiveAgent("calling");
    setTimeout(() => setActiveAgent("detail"), 300);
    setTimeout(() => setActiveAgent("decision"), 650);
    const res = await api.runAgents({
      customer_id: selectedCustomer,
      keypad_response: noAnswer ? null : keypad,
      customer_message: noAnswer ? "" : message,
      no_answer: noAnswer,
    });
    setSimResult(res);
    setActiveAgent(null);
    await loadAll();
  };

  const handleRagTest = async () => {
    const res = await api.queryRag(ragQuestion);
    setRagAnswer(res);
  };

  const handleRunTests = async () => {
    const res = await api.runTests();
    setTestResults(res.results || []);
  };

  const chartData = overview ? [
    { name: "Confirmed", value: overview.confirmed },
    { name: "Cancelled", value: overview.cancelled },
    { name: "No Answer", value: overview.no_answer },
    { name: "Urgent", value: overview.urgent },
    { name: "Handoffs", value: overview.human_handoffs },
  ] : [];

  return (
    <div className="min-h-screen bg-[#101426] text-[#F4F6FF] flex">
      <aside className="w-64 bg-[#181F35] border-r border-white/10 p-4 flex flex-col gap-1">
        <div className="px-2 py-3 mb-2">
          <div className="text-xl font-bold tracking-wider text-[#20D9E8]">SHRAMII</div>
          <div className="text-xs text-[#9AA7C2]">3D Voice AI Command Center</div>
        </div>
        {NAV_ITEMS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setTab(id)}
            className={`flex items-center gap-3 px-3 py-2 rounded-xl text-sm transition ${
              tab === id ? "bg-[#202A43] text-[#20D9E8] border border-[#20D9E8]/40" : "text-[#9AA7C2] hover:bg-[#202A43]/50"
            }`}
          >
            <Icon className="w-4 h-4" />
            <span className="truncate">{label}</span>
          </button>
        ))}
      </aside>

      <main className="flex-1 p-6 space-y-6 overflow-y-auto">
        <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-semibold capitalize">{tab.replace("-", " ")}</h1>
            <p className="text-sm text-[#9AA7C2]">LangGraph Multi-Agent Repair Scheduling • English & Hindi</p>
          </div>
          <span className="px-3 py-1 rounded-full text-xs bg-[#202A43] text-[#B5F36B] border border-[#B5F36B]/30">
            Simulation Ready
          </span>
        </motion.div>

        {tab === "overview" && (
          <>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {[
                ["Appointments", overview?.total_appointments ?? 0, "#20D9E8"],
                ["Technicians", overview?.total_technicians ?? 0, "#9270FF"],
                ["Waitlist", overview?.waiting_list_count ?? 0, "#B5F36B"],
                ["Open Handoffs", overview?.human_handoffs ?? 0, "#FF8B60"],
              ].map(([label, val, color]) => (
                <div key={label} className="glass-card rounded-2xl p-4">
                  <div className="text-xs text-[#9AA7C2]">{label}</div>
                  <div className="text-3xl font-bold mt-1" style={{ color }}>{val}</div>
                </div>
              ))}
            </div>
            <div className="grid md:grid-cols-2 gap-6">
              <div className="glass-card rounded-2xl p-4">
                <h2 className="text-sm font-semibold mb-3 text-[#9270FF]">Interactive 3D AI Intelligence Orb</h2>
                <AiOrbCanvas activeAgent={activeAgent} />
              </div>
              <div className="glass-card rounded-2xl p-4">
                <h2 className="text-sm font-semibold mb-3 text-[#20D9E8]">Appointment Status Distribution</h2>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData}>
                      <XAxis dataKey="name" stroke="#9AA7C2" />
                      <YAxis stroke="#9AA7C2" />
                      <Tooltip contentStyle={{ backgroundColor: "#202A43", border: "none" }} />
                      <Bar dataKey="value" fill="#20D9E8" radius={[8, 8, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </>
        )}

        {tab === "agents" && (
          <div className="space-y-6">
            <AiOrbCanvas activeAgent={activeAgent || (executions[0] ? "decision" : null)} />
            {(() => {
              const latest = executions[0];
              const ext = latest?.extracted_details || {};
              return (
                <div className="grid md:grid-cols-3 gap-4">
                  <div className="glass-card rounded-2xl p-4 space-y-2 text-sm">
                    <div className="font-semibold text-[#20D9E8]">Calling Agent</div>
                    <div className="text-xs text-[#9AA7C2]">Execution: <span className="text-[#F4F6FF]">{latest?.execution_id || "?"}</span></div>
                    <div className="text-xs text-[#9AA7C2]">Customer: <span className="text-[#F4F6FF]">{latest?.customer_id || "?"}</span></div>
                    <div className="text-xs text-[#9AA7C2]">Appointment: <span className="text-[#F4F6FF]">{latest?.appointment_id || "?"}</span></div>
                    <div className="text-xs text-[#9AA7C2]">Human Needed: <span className="text-[#F4F6FF]">{String(latest?.requires_human ?? false)}</span></div>
                  </div>
                  <div className="glass-card rounded-2xl p-4 space-y-2 text-sm">
                    <div className="font-semibold text-[#9270FF]">Detail Collection Agent</div>
                    <div className="text-xs text-[#9AA7C2]">Problem: <span className="text-[#F4F6FF]">{ext.appliance_problem || "?"}</span></div>
                    <div className="text-xs text-[#9AA7C2]">Landmark: <span className="text-[#F4F6FF]">{ext.address_landmark || "?"}</span></div>
                    <div className="text-xs text-[#9AA7C2]">Preferred Slot: <span className="text-[#F4F6FF]">{ext.preferred_time_slot || latest?.time_slot || "?"}</span></div>
                    <div className="text-xs text-[#9AA7C2]">Language: <span className="text-[#F4F6FF]">{ext.language || "?"}</span></div>
                  </div>
                  <div className="glass-card rounded-2xl p-4 space-y-2 text-sm">
                    <div className="font-semibold text-[#B5F36B]">Decision Agent</div>
                    <div className="text-xs text-[#9AA7C2]">Decision: <span className="text-[#20D9E8]">{latest?.decision || "READY"}</span></div>
                    <div className="text-xs text-[#9AA7C2]">Technician: <span className="text-[#F4F6FF]">{latest?.technician_id || "Unassigned"}</span></div>
                    <div className="text-xs text-[#9AA7C2]">Time Slot: <span className="text-[#F4F6FF]">{latest?.time_slot || "?"}</span></div>
                    <p className="text-xs text-[#9AA7C2] pt-1">{latest?.reason || "Awaiting LangGraph run."}</p>
                  </div>
                </div>
              );
            })()}
          </div>
        )}

        {tab === "simulation" && (
          <div className="grid md:grid-cols-2 gap-6">
            <div className="glass-card rounded-2xl p-5 space-y-4">
              <label className="block text-xs text-[#9AA7C2]">Customer</label>
              <select value={selectedCustomer} onChange={(e) => setSelectedCustomer(e.target.value)} className="w-full bg-[#181F35] border border-white/10 rounded-xl p-2.5 text-sm">
                {customers.map((c) => <option key={c.id} value={c.id}>{c.id} — {c.name} ({c.appliance_type})</option>)}
              </select>
              <div className="flex gap-2">
                {["1", "2", "3", "7"].map((k) => (
                  <button key={k} onClick={() => setKeypad(k)} className={`px-4 py-2 rounded-xl border ${keypad === k ? "border-[#20D9E8] text-[#20D9E8]" : "border-white/10"}`}>
                    Key {k}
                  </button>
                ))}
              </div>
              <textarea value={message} onChange={(e) => setMessage(e.target.value)} placeholder="Type English or Hindi customer reply..." className="w-full h-24 bg-[#181F35] border border-white/10 rounded-xl p-3 text-sm" />
              <div className="flex gap-3">
                <button onClick={() => executeSimulation(false)} className="px-4 py-2 rounded-xl bg-[#20D9E8] text-[#101426] font-semibold text-sm">Run Call</button>
                <button onClick={() => executeSimulation(true)} className="px-4 py-2 rounded-xl bg-[#FF8B60] text-[#101426] font-semibold text-sm">Simulate No Answer</button>
              </div>
            </div>
            <div className="glass-card rounded-2xl p-5">
              <div className="text-sm font-semibold text-[#B5F36B] mb-2">Structured Output & Decision</div>
              <pre className="text-xs overflow-auto text-[#F4F6FF]">{JSON.stringify(simResult || { info: "Run a simulated call" }, null, 2)}</pre>
            </div>
          </div>
        )}

        {tab === "appointments" && (
          <div className="glass-card rounded-2xl p-4 overflow-auto">
            <table className="w-full text-sm text-left">
              <thead><tr className="text-[#9AA7C2] border-b border-white/10"><th>ID</th><th>Customer</th><th>Slot</th><th>Problem</th><th>Status</th></tr></thead>
              <tbody>
                {appointments.map((a) => (
                  <tr key={a.id} className="border-b border-white/5">
                    <td className="py-2">{a.id}</td><td>{a.customer_id}</td><td>{a.time_slot}</td><td>{a.appliance_problem}</td><td className="text-[#20D9E8]">{a.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {tab === "details" && (
          <div className="grid md:grid-cols-2 gap-4">
            {customers.map((c) => (
              <div key={c.id} className="glass-card rounded-2xl p-4">
                <div className="font-semibold">{c.name} <span className="text-xs text-[#9AA7C2]">({c.id})</span></div>
                <div className="text-xs text-[#9AA7C2] mt-1">{c.appliance_type} • {c.address_landmark} • DNC: {String(c.do_not_call)}</div>
              </div>
            ))}
          </div>
        )}

        {tab === "schedule" && (
          <div className="glass-card rounded-2xl p-4 space-y-2">
            {schedule.length === 0 ? <div className="text-sm text-[#9AA7C2]">No scheduled assignments yet. Confirm a call in Call Simulation.</div> : schedule.map((s) => (
              <div key={s.id} className="p-3 rounded-xl bg-[#181F35] flex justify-between text-sm">
                <span>{s.technician_id} → {s.customer_id}</span>
                <span className="text-[#B5F36B]">{s.time_slot} ({s.source})</span>
              </div>
            ))}
          </div>
        )}

        {tab === "waitlist" && (
          <div className="glass-card rounded-2xl p-4 space-y-2">
            {waitlist.map((w) => (
              <div key={w.id} className="p-3 rounded-xl bg-[#181F35] flex justify-between text-sm">
                <span>Priority #{w.priority}: {w.customer_id} — {w.appliance_type}</span>
                <span className="text-[#9270FF]">{w.preferred_slot} ({w.status})</span>
              </div>
            ))}
          </div>
        )}

        {tab === "handoffs" && (
          <div className="space-y-4">
            <div className="flex gap-2">
              {["ALL", "HIGH", "MEDIUM"].map((p) => (
                <button key={p} onClick={() => setPriorityFilter(p)} className={`px-3 py-1.5 rounded-xl text-xs border ${priorityFilter === p ? "border-[#FF8B60] text-[#FF8B60]" : "border-white/10"}`}>{p}</button>
              ))}
            </div>
            {handoffs.map((h) => (
              <div key={h.id} className="glass-card rounded-2xl p-4 border-l-4 border-[#FF8B60]">
                <div className="flex justify-between"><span className="font-semibold">{h.id} — {h.customer_id}</span><span className="text-xs text-[#FF8B60]">{h.priority} • {h.status}</span></div>
                <p className="text-sm mt-1">{h.reason}</p>
                <p className="text-xs text-[#9AA7C2] mt-1">Message: {h.original_message || "N/A"}</p>
              </div>
            ))}
          </div>
        )}

        {tab === "logs" && (
          <div className="glass-card rounded-2xl p-4 space-y-2">
            {executions.map((e) => (
              <div key={e.execution_id} className="p-3 rounded-xl bg-[#181F35] text-xs">
                <div className="flex justify-between text-[#20D9E8]"><span>{e.execution_id} ({e.customer_id})</span><span>{e.decision}</span></div>
                <div className="text-[#9AA7C2] mt-1">{e.reason}</div>
              </div>
            ))}
          </div>
        )}

        {tab === "kb" && (
          <div className="grid md:grid-cols-2 gap-6">
            <div className="glass-card rounded-2xl p-4 space-y-3">
              <input value={ragQuestion} onChange={(e) => setRagQuestion(e.target.value)} className="w-full bg-[#181F35] border border-white/10 rounded-xl p-2.5 text-sm" />
              <button onClick={handleRagTest} className="px-4 py-2 rounded-xl bg-[#9270FF] text-white text-sm font-semibold">Query RAG</button>
              <pre className="text-xs bg-[#181F35] p-3 rounded-xl overflow-auto">{JSON.stringify(ragAnswer, null, 2)}</pre>
            </div>
            <div className="glass-card rounded-2xl p-4 space-y-2">
              {ragDocs.map((d) => <div key={d.id} className="p-2.5 rounded-xl bg-[#181F35] text-xs"><div className="text-[#20D9E8]">{d.id}</div><div className="text-[#9AA7C2] mt-1">{d.content}</div></div>)}
            </div>
          </div>
        )}

        {tab === "tests" && (
          <div className="glass-card rounded-2xl p-4 space-y-4">
            <button onClick={handleRunTests} className="px-4 py-2 rounded-xl bg-[#B5F36B] text-[#101426] font-semibold text-sm">Run All 8 Mandatory Tests</button>
            {testResults.map((t) => (
              <div key={t.test_name} className="p-3 rounded-xl bg-[#181F35] flex justify-between items-center text-sm">
                <div><div className="font-semibold">{t.test_name}</div><div className="text-xs text-[#9AA7C2]">{t.actual} ({t.execution_time_ms} ms)</div></div>
                <span className="px-2.5 py-1 rounded-lg text-xs bg-[#B5F36B]/20 text-[#B5F36B]">{t.status}</span>
              </div>
            ))}
          </div>
        )}

        {tab === "settings" && (
          <div className="glass-card rounded-2xl p-5 space-y-2 text-sm">
            <div>Gemini Configured: <span className="text-[#20D9E8]">{String(overview?.gemini_configured ?? false)}</span></div>
            <div>MongoDB Connected: <span className="text-[#9270FF]">{String(overview?.mongo_connected ?? false)}</span></div>
            <div>Telephony Mode: <span className="text-[#B5F36B]">Simulated (No credentials required)</span></div>
          </div>
        )}
      </main>
    </div>
  );
}
