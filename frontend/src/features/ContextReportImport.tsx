import {useState} from 'react';
import {Link} from 'react-router-dom';
import {get,post,type Row} from '../services/api';
import {Panel,useAction} from './ui';
const lines=(s:string)=>s.split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
export function ContextReportImport(){
 const a=useAction();
 const [document,setDocument]=useState(''),[raw,setRaw]=useState(''),[conditions,setConditions]=useState(''),[allergies,setAllergies]=useState(''),[medicines,setMedicines]=useState(''),[vitals,setVitals]=useState(''),[confirmed,setConfirmed]=useState(false);
 async function upload(file:File){
   const form=new FormData();form.append('file',file);form.append('scope','private');
   const d=await post('/patients/me/documents',form);const r=await get('/context/report-preview/'+d.id);
   setDocument(d.id);setRaw(r.extracted_text||'No text found. Use manual entry or the existing OCR feature.');
   setConditions(r.preview.conditions.map((x:Row)=>x.name).join('\n'));setAllergies(r.preview.allergies.map((x:Row)=>x.substance).join('\n'));setMedicines(r.preview.medicines.map((x:Row)=>x.name).join('\n'));
   setVitals(r.preview.vitals.map((x:Row)=>[x.vital_type,x.value,x.unit,x.measured_at].join(',')).join('\n'));setConfirmed(false);
   return r;
 }
 async function save(){
   const parsed=lines(vitals).map(line=>{const [vital_type,value,unit,measured_at]=line.split(',').map(x=>x.trim());if(!vital_type||value===''||!unit||!measured_at||!Number.isFinite(Number(value)))throw new Error('Check each reading: type,value,unit,date.');return {vital_type,value:Number(value),unit,measured_at,source:'patient_entered'}});
   return post('/context/report-confirm',{document_id:document,conditions:lines(conditions).map(name=>({name})),allergies:lines(allergies).map(substance=>({substance})),medicines:lines(medicines).map(name=>({name})),vitals:parsed,confirmed});
 }
 return <><Panel title="Step 1: Add your health history" subtitle="Upload a sample PDF, or enter records yourself.">
 <div className="notice warning">Educational use only. Do not upload real medical information.</div>{a.feedback}
 <div className="two-col"><div className="upload-box"><label>Upload sample PDF<input type="file" accept=".pdf" disabled={a.pending} onChange={e=>{const f=e.target.files?.[0];if(f)void a.run(()=>upload(f),'Report read. Review the extracted details below.');e.target.value=''}}/></label></div><div className="upload-box"><p>Prefer to enter the details yourself?</p><Link className="secondary-button" to="/records">Add health history manually</Link></div></div>
 {document&&<><h3>Report text — check before saving</h3><pre className="extracted">{raw}</pre><p className="muted">Only clearly labeled lines can be filled automatically. Edit or add missing details below. One entry per line.</p>
 <div className="form-grid"><label><span>Health conditions</span><textarea rows={4} value={conditions} onChange={e=>{setConditions(e.target.value);setConfirmed(false)}}/></label><label><span>Allergies</span><textarea rows={4} value={allergies} onChange={e=>{setAllergies(e.target.value);setConfirmed(false)}}/></label><label><span>Medicines</span><textarea rows={4} value={medicines} onChange={e=>{setMedicines(e.target.value);setConfirmed(false)}}/></label><label><span>Health readings (type,value,unit,ISO date)</span><textarea rows={4} value={vitals} onChange={e=>{setVitals(e.target.value);setConfirmed(false)}}/></label><label className="check-label full-field"><input type="checkbox" checked={confirmed} onChange={e=>setConfirmed(e.target.checked)}/> I checked these sample records and confirm they are correct.</label></div>
 <button className="primary-button" disabled={!confirmed||a.pending} onClick={()=>a.run(save,'Reviewed records saved')}>Save reviewed details</button></>}</Panel>
 <Panel title="Step 2: Add recent health readings"><Link className="primary-button" to="/vitals">Open vital signs</Link></Panel>
 <Panel title="Step 3: Check symptoms"><p className="muted">The new research model uses your supported symptoms and confirmed saved health records. It cannot provide a medical diagnosis or determine medical urgency.</p><Link className="primary-button" to="/assessment">Open symptom check</Link></Panel></>
}
