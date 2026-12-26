import axios from 'axios';
export const API_URL=(import.meta.env.VITE_API_URL??'http://localhost:8000').replace(/\/$/,'');
export type User={id:string;name:string;email:string;role:'patient'|'doctor'|'admin';status:string;verification_status?:string};
export type Session={access_token:string;refresh_token:string;user:User};
export type Row=Record<string,any>;
const KEY='medisense-demo-session';
export function getSession():Session|null{try{return JSON.parse(sessionStorage.getItem(KEY)||'null')}catch{return null}}
export function saveSession(s:Session|null){if(s)sessionStorage.setItem(KEY,JSON.stringify(s));else sessionStorage.removeItem(KEY)}
const plain=axios.create({baseURL:API_URL+'/api/v1',timeout:20000});
export const api=axios.create({baseURL:API_URL+'/api/v1',timeout:20000});
api.interceptors.request.use(config=>{const s=getSession();if(s)config.headers.Authorization='Bearer '+s.access_token;return config});
let renewal:Promise<Session>|null=null;
api.interceptors.response.use(r=>r,async err=>{
  const s=getSession(),cfg=err.config;
  if(err.response?.status===401&&s&&cfg&&!cfg._retried){
    cfg._retried=true;
    try{
      if(!renewal)renewal=plain.post<Session>('/auth/refresh',{refresh_token:s.refresh_token}).then(r=>r.data).finally(()=>{renewal=null});
      const updated=await renewal;saveSession(updated);cfg.headers.Authorization='Bearer '+updated.access_token;return api(cfg)
    }catch{saveSession(null);window.dispatchEvent(new Event('medisense-expired'))}
  }
  return Promise.reject(err)
});
export const get=async(path:string)=> (await api.get(path)).data;
export const post=async(path:string,body:unknown={})=>(await api.post(path,body)).data;
export const patch=async(path:string,body:unknown)=>(await api.patch(path,body)).data;
export async function auth(path:string,data:Row){return (await plain.post<Session>(path,data)).data}
export function message(e:unknown){if(axios.isAxiosError(e)){const d=e.response?.data?.detail;if(Array.isArray(d))return d.map(x=>x.msg).join('; ');return typeof d==='string'?d:e.message}return e instanceof Error?e.message:'Request failed'}
export async function download(path:string,name:string){const r=await api.get(path,{responseType:'blob'});const u=URL.createObjectURL(r.data);const a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
// Original foundation status, retained for system checks.
export async function fetchFoundation(){const h=await axios.get(API_URL+'/health');const r=await axios.get(API_URL+'/api/v1/status',{validateStatus:s=>s===200||s===503});return {health:h.data,readiness:r.data}}
