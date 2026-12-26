import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClientProvider, QueryClient } from '@tanstack/react-query';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { App } from './App';
const m=vi.hoisted(()=>({session:null as any,get:vi.fn(async(path:string)=>path.includes('trends')?{trends:[],recurring_symptoms:[],limitations:"Demo only"}:path==='/auth/me'?{id:'p1',name:'Sara Demo',role:'patient'}:[])}));
vi.mock('../services/api',()=>({getSession:()=>m.session,saveSession:(s:any)=>{m.session=s},get:m.get,post:vi.fn(async()=>({ok:true})),patch:vi.fn(),auth:vi.fn(async()=>({access_token:'a',refresh_token:'r',user:{id:'p1',name:'Sara Demo',role:'patient'}})),message:(e:any)=>String(e),download:vi.fn()}));
vi.mock('recharts',()=>({ResponsiveContainer:({children}:any)=><div>{children}</div>,LineChart:({children}:any)=><div>{children}</div>,Line:()=>null,XAxis:()=>null,YAxis:()=>null,CartesianGrid:()=>null,Tooltip:()=>null}));
function mount(path='/'){return render(<QueryClientProvider client={new QueryClient({defaultOptions:{queries:{retry:false}}})}><MemoryRouter initialEntries={[path]}><App/></MemoryRouter></QueryClientProvider>)}
describe('MediSense portal',()=>{
 beforeEach(()=>{m.session=null});
 it('displays sign in and sets demo credentials',()=>{mount();expect(screen.getByRole('heading',{name:'Welcome back'})).toBeInTheDocument();fireEvent.click(screen.getByRole('button',{name:'Patient'}));expect(screen.getByLabelText('Email address')).toHaveValue('patient@medisense.test')});
 it('signs in to role-specific patient navigation',async()=>{mount();fireEvent.click(screen.getByRole('button',{name:'Patient'}));fireEvent.click(screen.getByRole('button',{name:'Sign in'}));expect(await screen.findByRole('link',{name:'AI assessment'})).toBeInTheDocument();expect(screen.queryByText('User management')).not.toBeInTheDocument()});
 it('opens the actual assessment form',()=>{m.session={access_token:'a',refresh_token:'r',user:{id:'p1',name:'Sara Demo',role:'patient'}};mount('/assessment');expect(screen.getByRole('button',{name:'Analyse fictional symptoms'})).toBeDisabled();expect(screen.getByLabelText('Search symptoms')).toBeInTheDocument()});
});
