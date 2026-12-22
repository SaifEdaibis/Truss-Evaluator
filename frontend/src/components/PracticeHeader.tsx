import type {ReactNode} from 'react';

export function PracticeHeader({section,children}:{section:'trusses'|'frames';children?:ReactNode}){
  return <header className="appbar practice-bar"><div className="bar-inner">
    <a className="wordmark" href={location.href} aria-label="Truss Evaluator home">
      <svg width="34" height="30" viewBox="0 0 36 30" aria-hidden="true"><path d="M2 25 17 4 34 25ZM2 25h32M9.5 14.5 17 25l8.5-10.5M17 4v21" fill="none" stroke="currentColor" strokeWidth="2"/></svg>Truss Evaluator</a>
    <span className="course-tag">CIV100 <b>/</b> Mechanics</span>
    <nav aria-label="Practice category" className="practice-tabs">
      <a href="?" aria-current={section==='trusses'?'page':undefined}>Trusses</a>
      <a href="?practice=frames" aria-current={section==='frames'?'page':undefined}>Frames</a>
    </nav>
    <div className="global"><button onClick={()=>window.print()} title="Print the current question">Print</button>{children}</div>
  </div></header>;
}
