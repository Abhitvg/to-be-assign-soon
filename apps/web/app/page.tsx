"use client";

import { useRef, useState } from "react";

type EventType = "key_down" | "key_up" | "pointer" | "scroll" | "task";
type StudyEvent = {
  session_id: string;
  participant_code: string;
  task_id: string;
  event_type: EventType;
  elapsed_ms: number;
  payload: Record<string, string | number | boolean>;
};

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const TASKS = [
  { id: "copy", title: "Copy-typing task", instruction: "Type the short neutral phrase shown below. The application records only broad key-event categories and timing, never the characters.", prompt: "The quick brown fox jumps over the quiet garden wall." },
  { id: "form", title: "Form interaction task", instruction: "Enter a fictional display label and select a category. Do not enter real names or personal information.", prompt: "" },
  { id: "reading", title: "Reading and navigation task", instruction: "Read the short passage, scroll naturally if needed, then mark it complete.", prompt: "Reliable behavioural research depends on transparent methods, participant autonomy, careful data handling, and reproducible analysis." }
] as const;

export default function Home() {
  const [consented, setConsented] = useState(false);
  const [accepted, setAccepted] = useState(false);
  const [participantCode, setParticipantCode] = useState("");
  const [taskIndex, setTaskIndex] = useState(0);
  const [status, setStatus] = useState("Not started");
  const [eventCount, setEventCount] = useState(0);
  const [error, setError] = useState("");
  const queue = useRef<StudyEvent[]>([]);
  const sessionId = useRef("");
  const startedAt = useRef(0);
  const lastPointerAt = useRef(0);
  const task = TASKS[taskIndex];

  function record(eventType: EventType, taskId: string, payload: StudyEvent["payload"] = {}) {
    if (!accepted || !participantCode.trim() || !sessionId.current) return;
    queue.current.push({
      session_id: sessionId.current,
      participant_code: participantCode.trim(),
      task_id: taskId,
      event_type: eventType,
      elapsed_ms: Math.max(0, Date.now() - startedAt.current),
      payload
    });
    setEventCount(queue.current.length);
  }

  function begin() {
    if (!consented || participantCode.trim().length < 4) return;
    sessionId.current = crypto.randomUUID();
    startedAt.current = Date.now();
    setAccepted(true);
    setStatus("In progress");
    setError("");
  }

  function trackPointer(event: React.PointerEvent<HTMLElement>) {
    const now = Date.now();
    if (now - lastPointerAt.current < 100) return;
    lastPointerAt.current = now;
    const bounds = event.currentTarget.getBoundingClientRect();
    record("pointer", task.id, {
      x: Math.round(event.clientX - bounds.left),
      y: Math.round(event.clientY - bounds.top),
      pointer_type: event.pointerType
    });
  }

  async function finishTask() {
    const completion: StudyEvent = {
      session_id: sessionId.current,
      participant_code: participantCode.trim(),
      task_id: task.id,
      event_type: "task",
      elapsed_ms: Math.max(0, Date.now() - startedAt.current),
      payload: { action: "completed" }
    };
    queue.current.push(completion);
    setEventCount(queue.current.length);

    if (taskIndex < TASKS.length - 1) {
      setTaskIndex(index => index + 1);
      return;
    }

    setStatus("Submitting");
    setError("");
    try {
      const response = await fetch(`${API}/v1/events/batch`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ events: queue.current })
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail ?? `API returned ${response.status}`);
      setStatus("Validated — not stored");
      setError("The API validated the event batch but deliberately did not save it. No research dataset has been created.");
    } catch (err) {
      setStatus("Submission failed");
      setError(err instanceof Error ? err.message : "Could not submit events. Your event queue remains in this page until it is closed.");
    }
  }

  if (!accepted) return <main>
    <div className="eyebrow">Behavioural interaction study · prototype</div>
    <h1>Research interaction session</h1>
    <p>This is an engineering prototype for the proposed task-matched behavioural study. It is not an approved study deployment.</p>
    <section className="panel">
      <h2>Before you begin</h2>
      <div className="notice">Do not collect participant data until the responsible institution has approved the protocol, participant information, consent process, retention schedule and security controls.</div>
      <p>The prototype records event categories, relative pointer positions and elapsed timing. It does not intentionally read typed characters, clipboard contents or form values. Pointer coordinates can still be sensitive and must be justified in the approved protocol.</p>
      <label><span>Participant code (pseudonymous; supplied by the study team)</span></label>
      <input value={participantCode} onChange={event => setParticipantCode(event.target.value)} placeholder="e.g. P-0001" style={{padding:12,border:"1px solid #e3e8ef",borderRadius:9,width:"100%"}} />
      <label><input type="checkbox" checked={consented} onChange={event => setConsented(event.target.checked)} /> <span>I have read the institution-approved participant information and voluntarily agree to participate. This prototype checkbox is not a substitute for an approved consent process.</span></label>
      <div className="row"><button onClick={begin} disabled={!consented || participantCode.trim().length < 4}>Begin prototype session</button></div>
    </section>
    <p className="small">No raw text or key values are intentionally collected. This prototype has not undergone ethics, privacy or security review.</p>
  </main>;

  return <main>
    <div className="eyebrow">Participant session · {status}</div>
    <h1>{task.title}</h1>
    <p>{task.instruction}</p>
    <section className="panel" onPointerMove={trackPointer} onWheel={event => record("scroll", task.id, { delta: Math.round(event.deltaY) })}>
      <div className="notice">Events remain in page memory until submission. Do not enter personal, confidential or sensitive information.</div>
      {task.prompt && <div className="task"><strong>Task material</strong><p>{task.prompt}</p></div>}
      {task.id === "copy" && <input aria-label="Typing task field" placeholder="Type the phrase here" onKeyDown={() => record("key_down", task.id, { key_class: "character_or_control" })} onKeyUp={() => record("key_up", task.id, { key_class: "character_or_control" })} />}
      {task.id === "form" && <div className="task"><label>Fictional display label</label><input placeholder="Example label" onKeyDown={() => record("key_down", task.id, { key_class: "character_or_control" })} onKeyUp={() => record("key_up", task.id, { key_class: "character_or_control" })} /><label>Category</label><select aria-label="Category" onChange={event => record("task", task.id, { action: "category_selected", value: event.target.value })}><option value="">Choose one</option><option>Alpha</option><option>Beta</option><option>Gamma</option></select></div>}
      {task.id === "reading" && <button className="secondary" onClick={() => record("task", task.id, { action: "reading_complete" })}>I have finished reading</button>}
      <div className="row" style={{marginTop:24}}><button onClick={finishTask} disabled={status === "Submitting" || status === "Validated — not stored"}>Complete task</button><span className="small">Task {taskIndex + 1} of {TASKS.length} · {eventCount} local events</span></div>
      {error && <p className="notice" role="status">{error}</p>}
    </section>
    <p className="small">Participant code: {participantCode} · Session ID is generated randomly. Events are not research results.</p>
  </main>;
}
