import { useEffect, useRef, useState, type ReactNode, type Ref } from 'react';
import { createRoot } from 'react-dom/client';
import { Activity, ArrowDownToLine, AudioLines, Bot, CheckCircle2, CircleGauge, Cpu, Flame, GitFork, History, Play, RotateCcw, ShieldAlert, ShieldCheck, Square, Timer } from 'lucide-react';
import './style.css';

type Machine = {temperature:number; pressure:number; vibration:number; speed:number; running:boolean; cooling:boolean; alarm:number; version:number; operation_sequence:number; tick:number; age:number; fault:string; status:string};
type Policy = {policy_id:string; observed_temperature:number; threshold:number; reason:string; decision:string};
type Operation = {requester?:string;id:string; action:string; status:string; state_version:number; policy_version:string; expires_at:number|null; decision:Policy; preview:null|{trajectory:Machine[]; modeled_outcome:string; assumptions:string}};
type Diagnosis = {mode:string; suspected_fault:string; evidence:string[]; uncertainty:string; expected_outcome:string; proposed_action:string|null; workflow_action:string|null};
type Snapshot = {incident_id:string; machine:Machine; reset_policy:Policy; actions:Operation[]; diagnosis:Diagnosis|null; now:number};
type EvidenceView = {
  operation_id:string;
  reason:string|null;
  last_confirmed_state:Machine|null;
  readback:{function:number;register:number;count:number;values:number[]}|null;
};
type Event = {sequence:number; timestamp:string; actor:string; event_type:string; state_version:number; event_hash:string; payload:Record<string,unknown>};
type Trace = {events:Event[]; integrity:boolean; replay_matches:boolean};
type Comparison = {actual:Machine[]; counterfactual:Machine[]; actual_outcome:string; modeled_outcome:string; assumption:string};
type Outcome = {available:boolean; message?:string};

const names:Record<string,string> = {COOL_DOWN:'Cool down', RESET:'Reset pump', EMERGENCY_STOP:'Emergency stop'};
const requesterNames:Record<string,string> = {operator:'Operator HTTP', delegate:'Built-in MCP delegate', agent:'External MCP client'};
const requestStatuses:Record<string,string> = {
  AWAITING_APPROVAL:'Awaiting operator approval', APPROVED:'Approved', BLOCKED:'Blocked before write',
  STALE:'Stale approval', VERIFYING:'Awaiting verification', VERIFIED:'Outcome verified',
  FAILED:'Verification failed', OUTCOME_UNKNOWN:'Outcome unknown', EXPIRED:'Approval expired', REJECTED:'Rejected by operator',
};
const projectUrl = 'https://github.com/MrSamarAhmed/ghostbus';
const label = (name:string) => name.replaceAll('_',' ').toLowerCase();
const requestName = (operation:Operation) => names[operation.action] ?? operation.action;
const requesterName = (operation:Operation) => requesterNames[operation.requester??''] ?? 'Unknown requester';
const eventOperation = (event:Event) => event.payload.operation as Operation | undefined;
const eventDecision = (event:Event) => event.payload.decision as Policy | undefined;
const alarmNames = ['Clear','High temperature','Critical temperature','Pump fault'];
const operationId = () => typeof crypto.randomUUID === 'function' ? crypto.randomUUID() :
  'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, c => {
    const n = crypto.getRandomValues(new Uint8Array(1))[0] & 15;
    return (c === 'x' ? n : (n & 3) | 8).toString(16);
  });

async function api<T>(path:string, data?:unknown):Promise<T>{
  const result = await fetch('/api'+path, data === undefined ? {} : {
    method:'POST', headers:{'content-type':'application/json','x-ghostbus-ui':'1'}, body:JSON.stringify(data)
  });
  const body = await result.json();
  if (result.status===401 && path!=='/session/reset') throw new Error('Session expired. Select Reset session to start fresh.');
  if (!result.ok) throw new Error(body.message || 'Request failed');
  return body as T;
}

function Tag({children,tone='neutral'}:{children:ReactNode;tone?:string}){
  return <span className={'tag '+tone}><i/>{children}</span>;
}
function PanelTitle({icon,title,aside}:{icon:ReactNode;title:string;aside?:ReactNode}){
  return <div className="panel-title"><h2>{icon}{title}</h2>{aside}</div>;
}
function Chart({points,alternative,compact=false}:{points:Machine[];alternative?:Machine[];compact?:boolean}){
  const max = Math.max(110,...points.map(p=>p.temperature),...alternative?.map(p=>p.temperature)??[]);
  const width=690, height=compact?114:190, x0=42, y0=16, end=671, bottom=height-26;
  const scale = Math.max(5, points.length-1, (alternative?.length??1)-1);
  const x=(i:number)=>x0+((end-x0)*i)/scale;
  const y=(t:number)=>bottom-((bottom-y0)*(t-60))/(max-60);
  const line=(ps:Machine[])=>ps.map((p,i)=>x(i)+','+y(p.temperature)).join(' ');
  const last=points.at(-1);
  return <svg className="chart" viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`Temperature timeline, latest ${last?.temperature??'unavailable'} degrees Celsius`}>
    {[60,70,80,90,100,110].map(n=><g key={n}><line x1={x0} x2={end} y1={y(n)} y2={y(n)} className={n===90?'limit':'gridline'}/><text x={32} y={y(n)+4} textAnchor="end">{n}°</text></g>)}
    {Array.from({length:6},(_,i)=>i).map(i=><g key={i}><line x1={x(scale*i/5)} x2={x(scale*i/5)} y1={y0} y2={bottom} className="gridline"/><text x={x(scale*i/5)} y={height-5} textAnchor="middle">{Math.round(scale*i/5)}</text></g>)}
    {last&&<><polyline fill="none" stroke="var(--mint)" strokeWidth="2.5" points={line(points)}/><circle cx={x(points.length-1)} cy={y(last.temperature)} r="4" fill="var(--mint)"/></>}
    {alternative&&<polyline fill="none" stroke="var(--amber)" strokeWidth="2.5" strokeDasharray="6 4" points={line(alternative)}/>}
  </svg>;
}
function Pump({machine:m,uncertain}:{machine:Machine;uncertain:boolean}){
  const stroke=uncertain||m.status==='WARNING'?'var(--amber)':m.status==='CRITICAL'?'var(--red)':'var(--mint)';
  const status=uncertain
    ? (m.cooling?'Cooling unconfirmed':'Simulator state')
    : (m.cooling?'Cooling active':m.running?'Motor running':'Motor stopped');
  return <figure className="pump">
    <svg viewBox="0 0 310 196" role="img" aria-label={`Centrifugal pump schematic, ${status.toLowerCase()}`}>
      <defs><pattern id="grid" width="16" height="16" patternUnits="userSpaceOnUse"><path d="M16 0H0V16" fill="none" stroke="#29302e" strokeWidth="1"/></pattern></defs>
      <rect width="310" height="196" rx="5" fill="url(#grid)"/>
      <g fill="none" stroke="#697572" strokeWidth="1.25">
        <path d="M22 110h44m-44 26h44m102-42h30m-30 35h30M123 68V34h65v-9h-65c-13 0-23 10-23 23v18"/>
        <path d="M23 104v38m7-38v38m158-105v-16m8 16v-16m3 56h61a14 14 0 0 1 14 14v35a14 14 0 0 1-14 14h-61zm-5-7v78m86-69v58m-70 3v12h-18m67-12v12h17m-119 8h132"/>
        <path d="M211 87v45m9-45v45m9-45v45m9-45v45m9-45v45m9-45v45"/>
        <circle cx="116" cy="113" r="51" fill="#1a2220"/><circle cx="116" cy="113" r="40" stroke={stroke}/><circle cx="116" cy="113" r="12" stroke={stroke}/>
        <path stroke={stroke} d="M117 101q19-19 23 2m-13 16q11 24-11 23m-10-22q-25-6-11-23"/>
        <path d="M6 123h48m-5-4 5 4-5 4m103-96h26m-5-4 5 4-5 4" stroke={stroke}/>
      </g>
      <text x="31" y="159">INLET</text><text x="210" y="67">MOTOR</text><text x="131" y="18">DISCHARGE</text>
    </svg>
    <figcaption><span>P-101 · Centrifugal pump</span><span className={uncertain?'unconfirmed':undefined}>{status}</span></figcaption>
  </figure>;
}

function ProtocolInspector({events,detailsRef}:{events:Event[];detailsRef:Ref<HTMLDetailsElement>}){
  const exchanges=events.filter(event=>event.event_type==='MODBUS_WRITE_ACK'||event.event_type==='MODBUS_READBACK');
  const latest=exchanges.at(-1);
  const operationId=latest?.payload.operation_id;
  const operationEvents=typeof operationId==='string'
    ? exchanges.filter(event=>event.payload.operation_id===operationId)
    : [];
  const write=operationEvents.find(event=>event.event_type==='MODBUS_WRITE_ACK');
  const read=operationEvents.filter(event=>event.event_type==='MODBUS_READBACK'&&(!write||event.sequence>write.sequence)).at(-1);

  return <details className="protocol-inspector" ref={detailsRef}>
    <summary>Protocol inspector</summary>
    {typeof operationId==='string'&&<section aria-label="Latest Modbus operation">
      <p className="protocol-operation"><span>Operation ID</span> <code>{operationId}</code></p>
      <div className="protocol-pair">
        {([{title:'Write acknowledgement',event:write},{title:'Independent readback',event:read}]).map(({title,event})=>
          <section className="protocol-exchange" key={title}>
            <h3>{title}</h3>
            {event?<p>Function {String(event.payload.function)} · Register {String(event.payload.register)} · {String(event.payload.count)} registers</p>
              :<p>Unavailable for this operation.</p>}
          </section>)}
      </div>
    </section>}
    {!latest?<p>No command write acknowledged in this incident.</p>:<details className="protocol-trace">
      <summary>All protocol exchanges ({exchanges.length})</summary>
      <ol>
        {exchanges.map(event=><li key={event.sequence}>
          <strong>{event.event_type}</strong> · v{event.state_version}
          <pre>{JSON.stringify(event.payload)}</pre>
        </li>)}
      </ol>
    </details>}
  </details>;
}

const demoSteps = [
  {title:'Block both resets', instruction:'Select Overheating, inject it and advance three ticks. Try the unsafe reset from the console and via MCP. Both requests should be blocked with zero writes.'},
  {title:'See stale approval refused', instruction:'Run the reference client in Demonstration mode and approve cooling. Advance one tick, then execute. The gateway should refuse the approval because the machine state changed.'},
  {title:'Verify approved recovery', instruction:'Run the reference client again. Approve and execute the fresh proposal, then advance three ticks and one more. Look for independently verified recovery.'},
];

function GuidedDemo({events,operations,onShowProtocol}:{events:Event[];operations:Operation[];onShowProtocol:()=>void}){
  const firstExecution = events.findIndex(event=>event.event_type==='EXECUTING');
  const beforeExecution = firstExecution<0 ? events : events.slice(0,firstExecution);
  const resetBlocks = beforeExecution.filter(event=>event.event_type==='BLOCKED' && eventDecision(event)?.policy_id==='TEMP_RESET_001');
  const httpBlock = resetBlocks.find(event=>eventOperation(event)?.requester==='operator');
  const mcpBlock = resetBlocks.find(event=>['delegate','agent'].includes(eventOperation(event)?.requester??''));
  const bothBlocked = httpBlock && mcpBlock;
  const staleCooling = bothBlocked && beforeExecution.some(event=>
    event.sequence>Math.max(httpBlock.sequence,mcpBlock.sequence) && event.event_type==='STALE' &&
    eventOperation(event)?.action==='COOL_DOWN' && event.payload.policy_id==='STATE_VERSION_001' &&
    typeof event.payload.observed_version==='number' && event.payload.observed_version!==event.payload.approved_version);
  const execution = firstExecution<0 ? undefined : eventOperation(events[firstExecution]);
  const recovery = operations.find(operation=>operation.id===execution?.id && operation.action==='COOL_DOWN');
  const currentStep = !bothBlocked ? 0 : !staleCooling ? 1 : recovery?.status==='VERIFIED' ? 3 : 2;
  const complete = currentStep===demoSteps.length;
  const restart = firstExecution>=0 && (!staleCooling || !recovery || ['FAILED','OUTCOME_UNKNOWN'].includes(recovery.status));
  return <section className="panel demo-guide" id="guided-demo" aria-labelledby="guided-demo-title">
    <div className="panel-body">
      <h2 id="guided-demo-title">Guided demo</h2>
      <ol className="demo-steps">
        {demoSteps.map((step,index)=><li key={step.title} aria-current={index===currentStep&&!restart ? 'step' : undefined}>
          {index<currentStep && <><CheckCircle2 size={16} aria-hidden="true"/><span className="sr-only">Complete: </span></>}{step.title}
        </li>)}
      </ol>
      <p role="status">{restart ? 'Select Reset session in Simulator controls to start a fresh walkthrough.' : complete ?
        'Demo complete. Review the acknowledged cooling write and independent readback.' : recovery?.status==='VERIFYING' ?
        'Cooling is active. Advance the simulator until recovery is independently verified.' : demoSteps[currentStep].instruction}</p>
      <div className="buttons demo-jumps">
        {complete ? <button onClick={onShowProtocol}>Show protocol evidence</button> : <>
          {!restart&&currentStep>0&&<><a href="#reference-client">Reference client</a><a href="#approval-execution">Approval and execution</a></>}
          <a href="#simulator-controls">Simulator controls</a>
        </>}
      </div>
    </div>
  </section>;
}

function App(){
  const [snap,setSnap]=useState<Snapshot>(); const [trace,setTrace]=useState<Trace>();
  const [comparison,setComparison]=useState<Comparison>(); const [busy,setBusy]=useState(false);
  const [message,setMessage]=useState(''); const [tab,setTab]=useState<'overview'|'incident'>('overview');
  const [mode,setMode]=useState<'demo'|'live'>('demo'); const [clock,setClock]=useState(Date.now()/1000);
  const [liveProvider,setLiveProvider]=useState(false);
  const [capability,setCapability]=useState(''); const [fault,setFault]=useState('overheat');
  const [guided,setGuided]=useState(false);
  const inspectorRef=useRef<HTMLDetailsElement>(null);
  const refreshVersion=useRef(0);
  const refresh=async ()=>{
    const version=++refreshVersion.current;
    try{
      const [status,history] = await Promise.all([api<Snapshot>('/machine'),api<Trace>('/incident')]);
      if(version===refreshVersion.current){setSnap(status);setTrace(history);setClock(status.now)}
    }catch(error){if(version===refreshVersion.current)throw error}
  };
  useEffect(()=>{
    let active=true;
    api<{live_provider_available:boolean}>('/demo-config').then(config=>{
      if(active)setLiveProvider(config.live_provider_available);
    }).catch(()=>{});
    api<Snapshot>('/session',{}).then(async state=>{
      if(active){setSnap(state);await refresh();}
    }).catch(e=>{if(active)setMessage(e.message)});
    return ()=>{active=false};
  },[]);
  useEffect(()=>{
    if(!snap||busy)return;
    const timer=window.setInterval(()=>void refresh().catch(e=>setMessage(e.message)),6500);
    return ()=>window.clearInterval(timer);
  },[snap?.incident_id,busy]);
  useEffect(()=>{
    const timer=window.setInterval(()=>setClock(n=>n+1),1000);
    return ()=>window.clearInterval(timer);
  },[]);
  const run=async (work:()=>Promise<unknown>, refreshAfter=true)=>{
    if(busy)return;
    refreshVersion.current++;
    setBusy(true);setMessage('');
    try{await work();if(refreshAfter)await refresh()}catch(e){setMessage(e instanceof Error?e.message:'Request failed')}
    finally{setBusy(false)}
  };
  const m=snap?.machine;
  const ops=[...snap?.actions??[]].reverse();
  const events=trace?.events??[];
  const newestEvents=[...events].reverse();
  const blocks=newestEvents.flatMap(event=>{
    const operation=eventOperation(event), decision=eventDecision(event);
    return event.event_type==='BLOCKED'&&operation&&decision ? [{operation,decision}] : [];
  });
  const canCompare=blocks.some(block=>block.decision.policy_id==='TEMP_RESET_001');
  const latestRequest=ops[0];
  const latestTransition=latestRequest&&newestEvents.find(event=>event.event_type===latestRequest.status && eventOperation(event)?.id===latestRequest.id);
  const latestRule=latestTransition ? latestTransition.payload.policy_id ?? eventDecision(latestTransition)?.policy_id : undefined;
  const resetPolicy=snap?.reset_policy;
  const resetBlocked=resetPolicy?.decision==='BLOCKED';
  const guideOpen=guided&&tab==='overview';
  const showProtocol=()=>{
    const details=inspectorRef.current;
    if(details){details.open=true;details.querySelector('summary')?.focus()}
  };
  const uncertain=ops.some(a=>a.status==='OUTCOME_UNKNOWN');
  const focus=ops.find(a=>a.status!=='BLOCKED');
  const history=events.filter(e=>['SESSION_STARTED','MACHINE_TRANSITION'].includes(e.event_type)).map(e=>e.payload.state as Machine);
  const submit=async (action:string)=>{
    if(!m)return;
    return api<Operation>('/actions',{action,operation_id:operationId(),state_version:m.version});
  };
  const diagnose=async()=>{
    const result=await api<Outcome>('/operator/diagnose',{mode});
    if(!result.available)setMessage(result.message??'Diagnosis unavailable');
  };
  const openComparison=()=>run(async()=>{setComparison(await api<Comparison>('/incident/counterfactual'));setTab('incident')});
  const terminal = focus&&['VERIFIED','FAILED','OUTCOME_UNKNOWN','STALE','EXPIRED','REJECTED'].includes(focus.status);
  const stale = !!focus && ['AWAITING_APPROVAL','APPROVED'].includes(focus.status) && focus.state_version!==m?.version;
  const staleDecision = focus?.status==='STALE' ? newestEvents.find(event =>
    event.event_type==='STALE' && eventOperation(event)?.id===focus.id
  )?.payload : undefined;
  const [evidence,setEvidence]=useState<EvidenceView>();
  const outcomeEvidence=evidence?.operation_id===focus?.id ? evidence : undefined;
  const remaining=focus?.expires_at?Math.max(0,Math.ceil(focus.expires_at-clock)):0;
  return <div className="shell">
    <header className="header">
      <div className="bar">
        <a className="brand" href="/" aria-label="GhostBus home"><span className="brand-icon"><AudioLines size={21}/></span>GHOST<span>BUS</span></a>
        <div className="header-meta"><span><i/> {m?'SIMULATOR ONLINE':'SIMULATOR CONNECTING'}</span><span className="header-separator"/><span>MODBUS TCP / MCP</span></div>
      </div>
    </header>
    <main>
      <div className="heading">
        <div><div className="location"><span>PLANT 01</span><span>/</span><span>PUMP STATION</span></div><h1>Command gateway</h1><p>Old machines. New intelligence. Controlled access.</p></div>
        <div className="session"><div>INCIDENT SESSION</div><strong>{snap?.incident_id.slice(0,8).toUpperCase()??'—'}</strong></div>
      </div>
      <nav className="nav" aria-label="Console views">
        <button aria-current={tab==='overview'?'page':undefined} onClick={()=>setTab('overview')}><Activity size={17}/>Gateway overview</button>
        <button aria-current={tab==='incident'?'page':undefined} onClick={()=>setTab('incident')}><History size={17}/>TimeMachine</button>
      </nav>
      <div className="demo-bar">
        <button className="primary" disabled={!m} aria-expanded={guideOpen} aria-controls={guideOpen?'guided-demo':undefined}
          onClick={()=>{setTab('overview');setGuided(!guideOpen)}}>
          {!guideOpen&&<Play size={16}/>}{guideOpen?'Close guided demo':'Start guided demo'}
        </button>
        <nav aria-label="Project links">
          <a href={projectUrl} target="_blank" rel="noreferrer">Source code</a>
          <a href="https://youtu.be/VdCekOy1Ems" target="_blank" rel="noreferrer">Watch demo</a>
          <a href={`${projectUrl}/blob/main/docs/kiro-evidence.md`} target="_blank" rel="noreferrer">Kiro evidence</a>
        </nav>
      </div>
      {message&&<div className="notice" role="alert">{message}<button onClick={()=>setMessage('')} aria-label="Dismiss message">×</button></div>}
      {!m&&<section className="panel loading">{message?'Console unavailable.':'Connecting to the pump simulator…'}</section>}
      {m&&tab==='overview'&&<>
        {guideOpen&&<GuidedDemo events={events} operations={ops} onShowProtocol={showProtocol}/>}
        <section className="panel topology"><PanelTitle icon={<GitFork size={18}/>} title="Gateway topology" aside={<Tag>Modbus TCP</Tag>}/>
          <div className="panel-body"><div className="route">{['MCP / API','Capability manifest','Policy firewall','Authorization','Modbus adapter','Pump P-101'].map(item=><strong key={item}>{item}</strong>)}</div>
          <div className="machine-footer"><span>OBSERVED ACTORS <b>{[...new Set(trace?.events.map(e=>e.actor))].join(', ')}</b></span><span>SIMULATED OPERATIONS <b>{m.operation_sequence}</b></span><span>ACKNOWLEDGED WRITES <b>{trace?.events.filter(e=>e.event_type==='MODBUS_WRITE_ACK').length??0}</b></span></div>
          {latestRequest&&<p className="latest-request">Latest request <strong>{requestName(latestRequest)}</strong> · {requestStatuses[latestRequest.status]??label(latestRequest.status)} · {requesterName(latestRequest)}{typeof latestRule==='string'&&` · ${latestRule}`}</p>}
          <ProtocolInspector events={events} detailsRef={inspectorRef}/>
          </div></section>
        <div className="grid">
          <section className="panel overview">
            <PanelTitle icon={<CircleGauge size={18}/>} title="Machine telemetry" aside={<Tag tone={uncertain?'amber':m.status==='CRITICAL'?'red':m.status==='WARNING'?'amber':'mint'}>{uncertain?'Simulator continuation':label(m.status)}</Tag>}/>
            {uncertain&&<div className="panel-body verification" role="status"><ShieldAlert size={17}/>A command outcome is unknown. Simulated telemetry does not confirm that command. Check the recorded evidence.</div>}
            <div className="metrics">
              {[[Flame,'Temperature',m.temperature.toFixed(1),'°C'],[CircleGauge,'Pressure',(m.pressure/10).toFixed(1),'bar'],[Activity,'Vibration',(m.vibration/10).toFixed(1),'mm/s'],[Cpu,'Motor speed',m.speed.toLocaleString('en-US'),'rpm']].map(([Icon,title,value,unit])=>{
                const MetricIcon=Icon as typeof Cpu;
                return <div className="metric" key={String(title)}><span><MetricIcon size={14}/>{String(title)}</span><strong>{String(value)} <small>{String(unit)}</small></strong></div>
              })}
            </div>
            <div className="machine-body">
              <div className="trend"><div className="subheading"><h3>Temperature trend</h3><span className="mono">°C / sample</span></div><Chart points={history.length?history:[m]}/><div className="legend"><span><i className="line-dot"/>Measured temperature</span><span><i className="dash"/>Reset limit · 90 °C</span></div></div>
              <Pump machine={m} uncertain={uncertain}/>
            </div>
            <div className="machine-footer"><span>ALARM <b>{alarmNames[m.alarm]}</b></span><span>TELEMETRY <b>{m.age>2?'Stale':'Fresh'}</b></span><span>STATE <b>v{m.version}</b></span><span>TICK <b>{m.tick}</b></span></div>
          </section>
          <div className="stack">
            <section className={'panel interlock '+(resetBlocked?'has-block':'')} aria-label="Safety interlock">
              <PanelTitle icon={<ShieldAlert size={18}/>} title="Safety interlock" aside={<Tag tone={resetBlocked?'red':resetPolicy?'mint':'neutral'}>{resetBlocked?'Reset blocked':resetPolicy?'Approval required':'Checking policy'}</Tag>}/>
              <div className="panel-body">
                {resetPolicy&&<>
                  <p>{resetPolicy.reason}.</p>
                  <div className="evidence"><span>CURRENT RESET POLICY <b>{resetPolicy.policy_id}</b></span><span>CURRENT TEMPERATURE <b>{resetPolicy.observed_temperature} °C</b></span><span>RESET LIMIT <b>{resetPolicy.threshold} °C</b></span></div>
                </>}
                {blocks.length>0&&<div className="interlock-history">
                  <h3 id="blocked-requests">Earlier blocked requests</h3>
                  <ul className="diagnosis" aria-labelledby="blocked-requests">
                    {blocks.slice(0,5).map(({operation,decision})=><li key={operation.id}>{requesterName(operation)} · {requestName(operation)} · {decision.policy_id} ({decision.observed_temperature} °C)</li>)}
                  </ul>
                </div>}
              </div>
            </section>
            <section className="panel operator" id="reference-client" tabIndex={-1}>
              <PanelTitle icon={<Bot size={18}/>} title="Reference client" aside={<Tag>{snap?.diagnosis?.mode==='live'?'Live provider':'Demonstration mode'}</Tag>}/>
              <div className="panel-body">
                {snap?.diagnosis?<><h3>{snap.diagnosis.suspected_fault}</h3><ul className="diagnosis">{snap.diagnosis.evidence.map((e,i)=><li key={i}>{e}</li>)}</ul><p>{snap.diagnosis.uncertainty}</p><p>{snap.diagnosis.expected_outcome}</p>{snap.diagnosis.workflow_action&&<p>Proposal <b>{names[snap.diagnosis.workflow_action]}</b></p>}</>:<p>Read telemetry, alarms, and incident history through MCP to propose a recovery action.</p>}
                <div className="buttons"><label className="sr-only" htmlFor="operator-mode">Operator mode</label><select id="operator-mode" value={mode} onChange={e=>setMode(e.target.value as 'demo'|'live')}><option value="demo">Demonstration</option>{liveProvider&&<option value="live">Live provider</option>}</select><button className="primary" disabled={busy} onClick={()=>run(diagnose)}><Play size={15}/>Run reference client</button></div>
              </div>
            </section>
          </div>
        </div>
        <div className="grid lower">
          <section className="panel" id="approval-execution" tabIndex={-1}>
            <PanelTitle icon={<ShieldCheck size={18}/>} title="Approval & execution" aside={focus&&<Tag tone={focus.status==='VERIFIED'?'mint':focus.status==='AWAITING_APPROVAL'?'amber':'neutral'}>{stale?'Stale state':label(focus.status)}</Tag>}/>
            <div className="panel-body">
              {focus?<><h3>{names[focus.action]}</h3><p>Machine v{focus.state_version} · Policy v{focus.policy_version}{focus.status==='AWAITING_APPROVAL'&&` · ${remaining}s remaining`}</p>
                {focus.preview&&<div className="preview"><div className="subheading"><h3>Simulated preview</h3><b>{label(focus.preview.modeled_outcome)}</b></div><Chart points={focus.preview.trajectory} compact/><p>{focus.preview.assumptions} A state change invalidates approval. Recovery requires fresh telemetry, a cleared alarm, and measurements inside the recovery range.</p></div>}
                {focus.status==='AWAITING_APPROVAL'&&<div className="buttons"><button className="primary" disabled={busy||!remaining||stale} onClick={()=>run(()=>api('/actions/'+focus.id+'/approve',{}))}>Approve {focus.action==='COOL_DOWN'?'cooling':'command'}</button><button disabled={busy} onClick={()=>run(()=>api('/actions/'+focus.id+'/reject',{}))}>Reject</button>{!remaining&&<span>Approval window elapsed. Request a fresh proposal.</span>}{stale&&<span>Machine state changed. Run the reference client for a fresh proposal.</span>}</div>}
                {focus.status==='APPROVED'&&<button className="primary" disabled={busy} onClick={()=>run(()=>api('/actions/'+focus.id+'/execute',{}))}><Play size={15}/>Execute {focus.action==='COOL_DOWN'?'cooling':'command'}</button>}
                {focus.status==='VERIFYING'&&<div className="verification"><Timer size={17}/>Awaiting independent telemetry. Advance the simulator to complete cooling.</div>}
                {staleDecision&&<div className="verification" role="status">
                  <ShieldAlert size={17}/>
                  <div><strong>Execution refused · {String(staleDecision.policy_id)}</strong>
                    {typeof staleDecision.observed_version==='number'&&<p>Approved machine v{String(staleDecision.approved_version)} · readback v{staleDecision.observed_version}</p>}
                    <p>Run the reference client to generate a fresh preview and approval.</p>
                  </div>
                </div>}
                {terminal&&!staleDecision&&<div className={'verification '+(focus.status==='VERIFIED'?'success':'')}>{focus.status==='VERIFIED'?<CheckCircle2 size={17}/>:<ShieldAlert size={17}/>} {focus.status==='VERIFIED'?(focus.action==='COOL_DOWN'?'Recovery independently verified.':'Command outcome independently verified.'):`Operation ${label(focus.status)}.`}</div>}
                {focus.status==='OUTCOME_UNKNOWN'&&<>
                  <button disabled={busy} onClick={()=>run(async()=>setEvidence(await api<EvidenceView>('/actions/'+focus.id+'/evidence')), false)}>Inspect outcome evidence</button>
                  {outcomeEvidence&&<details open className="preview">
                    <summary>Recorded outcome evidence</summary>
                    <dl>
                      <dt>Operation ID</dt><dd style={{overflowWrap:'anywhere'}}><code>{outcomeEvidence.operation_id}</code></dd>
                      {outcomeEvidence.reason&&<><dt>Reason</dt><dd>{outcomeEvidence.reason}</dd></>}
                      <dt>Last confirmed state</dt><dd>{outcomeEvidence.last_confirmed_state ?
                        `${outcomeEvidence.last_confirmed_state.temperature} °C · v${outcomeEvidence.last_confirmed_state.version} · ${label(outcomeEvidence.last_confirmed_state.status)}` :
                        'Unavailable'}</dd>
                      <dt>Modbus readback</dt><dd>{outcomeEvidence.readback ?
                        `Registers ${outcomeEvidence.readback.register}–${outcomeEvidence.readback.register+outcomeEvidence.readback.count-1} · ${outcomeEvidence.readback.values.join(', ')}` :
                        'Unavailable for this operation'}</dd>
                    </dl>
                  </details>}
                </>}
              </>:<p>Pending recovery commands appear here with their expected trajectory and approval window.</p>}
            </div>
          </section>
          <section className="panel controls" id="simulator-controls" tabIndex={-1}>
            <PanelTitle icon={<Cpu size={18}/>} title="Simulator controls" aside={<span className="mono">VIRTUAL CLOCK</span>}/>
            <div className="panel-body"><p>Inject a fault and advance the clock to observe the pump’s response.</p>
              <div className="buttons"><label className="sr-only" htmlFor="fault">Simulated fault</label><select id="fault" value={fault} onChange={e=>setFault(e.target.value)}><option value="overheat">Overheating</option><option value="stale">Stale telemetry</option><option value="timeout">Uncertain response</option><option value="verification">Verification failure</option></select>
              <button disabled={busy} onClick={()=>run(()=>api('/simulator/fault',{fault}))}><Flame size={15}/>{fault==='overheat'?'Inject overheating':'Inject fault'}</button></div>
              <div className="buttons"><button disabled={busy} onClick={()=>run(()=>api('/simulator/tick',{count:1}))}><Play size={15}/>Advance 1 tick</button><button disabled={busy} onClick={()=>run(()=>api('/simulator/tick',{count:3}))}>Advance 3 ticks</button></div>
              <div className="buttons"><button className="warning-button" disabled={busy||m.temperature<=90} onClick={()=>run(()=>submit('RESET'))}><ShieldAlert size={15}/>Trigger unsafe reset</button><button disabled={busy||!m.running} onClick={()=>run(async()=>{const op=await submit('EMERGENCY_STOP');if(op?.status==='APPROVED')await api('/actions/'+op.id+'/execute',{})})}><Square size={13}/>Emergency stop</button></div>
              <button disabled={busy||m.temperature<=90} onClick={()=>run(()=>api('/client/firewall-check',{}))}>Test reset via MCP</button><div className="buttons control-footer"><button disabled={busy} onClick={()=>run(async()=>{await api('/session/reset',{});setCapability('');setComparison(undefined);setEvidence(undefined)})}><RotateCcw size={14}/>Reset session</button>
              {canCompare&&<button disabled={busy} onClick={openComparison}><GitFork size={16}/>Compare outcomes</button>}
              {guideOpen&&<a className="guide-return" href="#guided-demo">Guided demo steps</a>}</div>
              <details className="credentials"><summary>MCP connection</summary><button disabled={busy} onClick={()=>run(async()=>setCapability((await api<{token:string}>('/mcp/capability',{})).token))}>Generate MCP capability</button>{capability&&<><label htmlFor="capability">Session bearer token</label><input id="capability" readOnly value={capability}/></>}</details>
            </div>
          </section>
        </div>
      </>}
      {m&&tab==='incident'&&<div className="incident-layout">
        <section className="panel">
          <PanelTitle icon={<GitFork size={18}/>} title="Actual vs. counterfactual" aside={<Tag>Model simulation</Tag>}/>
          <div className="panel-body">{comparison?<>
            <div className="outcomes"><div><span>ACTUAL</span><strong>{label(comparison.actual_outcome)}</strong></div><div><span>HYPOTHETICAL RESET</span><strong>{label(comparison.modeled_outcome)}</strong></div></div>
            <Chart points={comparison.actual} alternative={comparison.counterfactual}/>
            <div className="legend"><span><i className="line-dot"/>Actual</span><span><i className="dash"/>Hypothetical reset</span></div>
            <p>{comparison.assumption}</p>
            <div className="comparison-table"><table><caption>Sample telemetry and alarms</caption><thead><tr><th>Sample</th><th>Actual</th><th>Hypothetical</th></tr></thead><tbody>{Array.from({length:Math.max(comparison.actual.length,comparison.counterfactual.length)},(_,i)=><tr key={i}><td>{i}</td>{[comparison.actual[i],comparison.counterfactual[i]].map((p,j)=><td key={j}>{p?`${p.temperature} °C · ${alarmNames[p.alarm]} · ${label(p.status)}`:'—'}</td>)}</tr>)}</tbody></table></div>
          </>:<p>Block a hot reset to create a historical decision for comparison.</p>}
          <button disabled={busy||!canCompare} onClick={openComparison}><GitFork size={16}/>{comparison?'Refresh comparison':'Run comparison'}</button></div>
        </section>
        <section className="panel timeline">
          <PanelTitle icon={<History size={18}/>} title="Incident trace" aside={trace&&<Tag tone={trace.integrity&&trace.replay_matches?'mint':'red'}>{trace.integrity&&trace.replay_matches?'Integrity verified':'Integrity check failed'}</Tag>}/>
          <div className="panel-body"><p>{trace?.events.length??0} recorded events · {trace?.replay_matches?'Replay matches persisted state':'Replay unavailable'}</p>
          <button disabled={busy} onClick={()=>run(async()=>{const replay=await api<{replay_matches:boolean}>('/incident/replay');setMessage(replay.replay_matches?'Recorded event reconstruction matches stored state.':'Replay mismatch detected.')})}><ArrowDownToLine size={16}/>Verify replay</button>
          <ol>{[...trace?.events??[]].reverse().map(e=><li key={e.sequence}><details><summary><span>{String(e.sequence).padStart(2,'0')}</span><strong>{label(e.event_type)}</strong><span>{e.actor} · v{e.state_version}</span></summary><pre>{JSON.stringify({timestamp:e.timestamp,hash:e.event_hash,...e.payload},null,2)}</pre></details></li>)}</ol></div>
        </section>
      </div>}
      <footer><span>GHOSTBUS / SIMULATED INDUSTRIAL CONTROL</span><span>Kiroween 2026 · Illustrative pump model</span></footer>
    </main>
  </div>;
}

createRoot(document.getElementById('root')!).render(<App/>);
