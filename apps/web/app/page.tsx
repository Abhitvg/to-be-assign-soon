"use client";

import { useMemo, useState } from "react";

type StudyEvent = {
  session_id: string;
  participant_code: string;
  task_id: string;
  event_type: "key_down" | "key_up" | "pointer" | "scroll" | "task";
  elapsed_ms: number;
  payload: Record<string, string | number | boolean>;
};

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const TASKS = [
  { id: "copy", title: "Copy-typing task", instruction: "Type the short neutral phrase shown below into the field. This prototype does not transmit or store the text you type.", prompt: "The quick brown fox jumps over the quiet garden wall." },
  { id: "form", title: "Form interaction task", instruction: "Enter a preferred display label and select a category. Use fictional information only.", prompt: "" },
  { id: "reading", title: "Reading and navigation task", instruction: "Read the short passage, then indicate when you have finished. Scroll naturally if needed.", prompt: "Reliable behavioural research depends on transparent methods, participant autonomy, careful data handling, and reproducible analysis." }
] as const;

export default function Home() {
  const [consented, setConsented] = useState(false);
  const [accepted, setAccepted] = useState(false);
  const [participantCode, setParticipantCode] = useState("");
  const [taskIndex, setTaskIndex] = useState(0);
  const [status, setStatus] = useState("Not started");
  const [events, setEvents] = useState<StudyEvent[]>([]);
  const startedAt = useMemo(() => Date.now(), []);
  const task = TASKS[taskIndex];

  function log(event_type: StudyEvent["event_type"], payload: StudyEvent["payload"] = {}) {
    if (!accepted || !participantCode.trim()) return;
    setEvents(prev => [...prev, {
      session_id: sessionStorage.getItem("study_session") ?? "pending",
      participant_code: participantCode.trim(),
      task_id: task.id,
      event_type,
      elapsed_ms: Date.now() - startedAt,
      payload
    }]);
  }

  function begin() {
    if (!consented || participantCode.trim().length < 4) return;
    sessionStorage.setItem("study_session", crypto.randomUUID());
    setAccepted(true);
    setStatus("In progress");
  }

  async function finishTask() {
    log("task", { action: "completed" });
    if (taskIndex < TASKS.length - 1) setTaskIndex(i => i + 1);
    else {
      const sessionId = sessionStorage.getItem("study_session");
      const payload = events.map(e => ({ ...e, session_id: sessionId ?? e.session_id }));
      try {
        const response = await fetch(`${API}/v1/events/batch`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ events: payload })
        });
        if (!response.ok) throw new Error(`API returned ${response.status}`);
        setStatus("Submitted");
      } catch {
        setStatus("Completed locally; upload unavailable. Contact the study team.");
      }
    }
  }

  if (!accepted) return <main>
    <div className="eyebrow">Behavioural interaction study · prototype</div>
    <h1>Research interaction session</h1>
    <p>This prototype demonstrates a consent-gated workflow for a study of human interaction timing. It is not an approved study deployment.</p>
    <section className="panel">
      <h2>Before you begin</h2>
      <div className="notice">Do not use this application to collect participant data until the responsible institution has approved the protocol, consent language, retention schedule, and security controls.</div>
      <p>The prototype is configured not to capture typed characters. It records event categories and elapsed timing metadata only. A study team must provide the final participant information and approved consent language.</p>
      <label> <span>Participant code (pseudonymous; supplied by the study team)</span></label>
      <input value={participantCode} onChange={e => setParticipantCode(e.target.value)} placeholder="e.g. P-0001" style={{padding:12,border:"1px solid #e3e8ef",borderRadius:9,width:"100%"}} />
      <label><input type="checkbox" checked={consented} onChange={e => setConsented(e.target.checked)} /> <span>I have read the institution-approved participant information and voluntarily agree to participate. This checkbox is a prototype control and does not replace an approved consent process.</span></label>
      <div className="row"><button onClick={begin} disabled={!consented || participantCode.trim().length < 4}>Begin prototype session</button></div>
    </section>
    <p className="small">No raw text or key values are intentionally collected. This prototype has not undergone a security or ethics review.</p>
  </main>;

  return <main>
    <div className="eyebrow">Participant session · {status}</div>
    <h1>{task.title}</h1>
    <p>{task.instruction}</p>
    <section className="panel">
      <div className="notice">Session events are held in page memory until submission. Do not enter personal or sensitive information.</div>
      {task.prompt && <div className="task"><strong>Task material</strong><p>{task.prompt}</p></div>}
      {task.id === "copy" && <input aria-label="Typing task field" placeholder="Type the phrase here" onKeyDown={() => log("key_down", { key_class: "character_or_control" })} onKeyUp={() => log("key_up", { key_class: "character_or_control" })} />}
      {task.id === "form" && <div className="task"><label>Fictional display label</label><input placeholder="Example label" onKeyDown={() => log("key_down", { key_class: "character_or_control" })} onKeyUp={() => log("key_up", { key_class: "character_or_control" })} /><label>Category</label><select aria-label="Category" onChange={e => log("task", { action: "category_selected", value: e.target.value })}><option>Choose one</option><option>Alpha</option><option>Beta</option><option>Gamma</option></select></div>}
      {task.id === "reading" && <button className="secondary" onClick={() => log("task", { action: "reading_complete" })}>I have finished reading</button>}
      <div className="row" style={{marginTop:24}}><button onClick={finishTask}>Complete task</button><span className="small">Task {taskIndex + 1} of {TASKS.length} · {events.length} local events</span></div>
    </section>
    <p className="small">Participant code: {participantCode} · Session events are not a research result until collected under an approved protocol.</p>
  </main>;
}
