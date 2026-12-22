import React from 'react';
import type {AnswerField} from '../api';
import {validEntry,type Attempt} from '../practice';
export function AnswerPanel({fields,attempt,change,submit,disabled}:{fields:AnswerField[];attempt:Attempt;change:(k:string,v:string)=>void;submit:(keys:string[])=>void;disabled:boolean}){
 const valid=(f:AnswerField)=>validEntry(f.kind,attempt.answers[f.key]??'');
 return <section className="sheet answers"><div className="section-head"><h2>Your answers</h2><span>{Object.values(attempt.checks).filter(Boolean).length} / {fields.length} correct</span></div>
 {fields.some(f=>f.key.startsWith('member:'))&&<p className="muted">Enter the member magnitude in kN and select its classification separately.</p>}
 {fields.some(f=>f.key.startsWith('reaction:'))&&<p className="muted">Positive x points right and positive y points up. A positive normal reaction points 90° counterclockwise from the stated surface direction.</p>}
 <div className="answer-list">{fields.map(f=>{const v=attempt.answers[f.key]??'',status=attempt.checks[f.key];
 return <div className="answer-row" key={f.key}><label htmlFor={'ans-'+f.key}>{f.label}</label><div className="answer-entry">
 {f.kind==='classification'?<select id={'ans-'+f.key} aria-describedby={'unit-'+f.key+' status-'+f.key} value={v} disabled={disabled} onChange={e=>change(f.key,e.target.value)}><option value="">Choose state</option>{['tension','compression','zero'].map(s=><option value={s} key={s}>{s}</option>)}</select>:
 <input id={'ans-'+f.key} aria-describedby={'unit-'+f.key+' status-'+f.key} autoComplete="off" maxLength={300} placeholder={f.kind==='members'?'AB, CD':'Enter value'} value={v} disabled={disabled} onChange={e=>change(f.key,e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&valid(f)&&!disabled)submit([f.key])}}/>}
 <span id={'unit-'+f.key}>{f.unit}</span></div><button disabled={disabled||!valid(f)||status!==undefined} aria-label={'Check '+f.label} onClick={()=>submit([f.key])}>Check</button>
 <output id={'status-'+f.key} className={status?'good':'bad'}>{status===undefined?'':status?'✓ Correct':'× Incorrect'}</output></div>})}</div>
 <button className="primary" disabled={disabled||!fields.length||!fields.every(valid)||fields.every(f=>attempt.checks[f.key]!==undefined)} onClick={()=>submit(fields.map(f=>f.key))}>Check all answers</button></section>
}
