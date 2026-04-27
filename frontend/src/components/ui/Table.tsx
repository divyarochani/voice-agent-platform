import { ReactNode } from 'react';
interface Col { key: string; label: string; className?: string; }
interface Props { cols: Col[]; rows: Record<string,ReactNode>[]; emptyMsg?: string; }

export function Table({ cols, rows, emptyMsg='No data yet.' }: Props) {
  return (
    <div className="w-full overflow-x-auto">
      <table className="w-full border-collapse">
        <thead>
          <tr className="border-b-[1.5px] border-border">
            {cols.map(c => <th key={c.key} className={`text-[10px] font-bold uppercase tracking-[.07em] text-text-3 px-3.5 py-2.5 text-left ${c.className||''}`}>{c.label}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.length===0
            ? <tr><td colSpan={cols.length} className="text-center text-text-3 text-[13px] py-8">{emptyMsg}</td></tr>
            : rows.map((row,i) => (
              <tr key={i} className="border-b border-border/50 hover:bg-bg transition-colors last:border-0">
                {cols.map(c => <td key={c.key} className={`px-3.5 py-3 text-[13px] text-text-2 ${c.className||''}`}>{row[c.key]}</td>)}
              </tr>
            ))}
        </tbody>
      </table>
    </div>
  );
}
