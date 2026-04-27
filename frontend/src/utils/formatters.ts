export const fmtPhone  = (p: string) => p.replace(/(\+91)(\d{5})(\d{5})/, '$1 $2 $3');
export const fmtDate   = (d: string) => new Date(d).toLocaleDateString('en-IN', { day:'2-digit', month:'short', year:'numeric' });
export const fmtTime   = (d: string) => new Date(d).toLocaleTimeString('en-IN', { hour:'2-digit', minute:'2-digit' });
export const fmtDur    = (s: number) => s < 60 ? `${s}s` : `${Math.floor(s/60)}m ${s%60}s`;
export const fmtRupees = (n: number) => `₹${n.toLocaleString('en-IN')}`;
export const initials  = (name: string) => name.split(' ').map(w => w[0]).join('').toUpperCase().slice(0,2);
export const agentId   = (bizName: string, count: number) =>
  `AGT-${bizName.replace(/\s+/g,'').substring(0,3).toUpperCase()}-${String(count).padStart(3,'0')}`;
