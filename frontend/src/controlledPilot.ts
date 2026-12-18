// Aggregate, browser-only pilot evaluation; no patients or institutional identifiers.
export const PILOT_HEADER='day,phase,arm,requested,completed,disruption_minutes'
type Row={day:string;phase:'before'|'after';arm:'intervention'|'comparison';requested:number;completed:number;disruption_minutes:number}
type Group={days:number;requested:number;completed:number;completion_percent:number;mean_daily_disruption_minutes:number}
const dayMs=86400000
function validDay(d:string){return /^\d{4}-\d\d-\d\d$/.test(d)&&Number.isFinite(Date.parse(d))&&new Date(d).toISOString().slice(0,10)===d}
const average=(a:number[])=>a.reduce((s,x)=>s+x,0)/a.length
function summarize(rows:Row[]):Group{const requested=rows.reduce((s,r)=>s+r.requested,0),completed=rows.reduce((s,r)=>s+r.completed,0);return {days:rows.length,requested,completed,completion_percent:100*completed/requested,mean_daily_disruption_minutes:average(rows.map(r=>r.disruption_minutes))}}
function contrast(bi:Group,ai:Group,bc:Group,ac:Group){return {intervention_change_pp:ai.completion_percent-bi.completion_percent,comparison_change_pp:ac.completion_percent-bc.completion_percent,adjusted_change_pp:(ai.completion_percent-bi.completion_percent)-(ac.completion_percent-bc.completion_percent),adjusted_disruption_minutes:(ai.mean_daily_disruption_minutes-bi.mean_daily_disruption_minutes)-(ac.mean_daily_disruption_minutes-bc.mean_daily_disruption_minutes)}}
export function evaluateControlledPilot(raw:string,changeDate:string){
 if(!validDay(changeDate))throw Error('Enter the predefined intervention date.')
 const lines=raw.trim().split(/\r?\n/)
 if(lines.shift()?.trim()!==PILOT_HEADER)throw Error('Use the exact controlled-pilot template header.')
 if(lines.length<112||lines.length>728)throw Error('Provide 28–182 days in each phase, with both arms per day.')
 const seen=new Set<string>()
 const rows:Row[]=lines.map((line,i)=>{
  const cells=line.split(',').map(x=>x.trim())
  if(cells.length!==6)throw Error('Unexpected fields on row '+(i+2))
  const [day,phase,arm,r,c,d]=cells
  if(!validDay(day)||!['before','after'].includes(phase)||!['intervention','comparison'].includes(arm))throw Error('Invalid date, phase or arm on row '+(i+2))
  if((phase==='before'&&day>=changeDate)||(phase==='after'&&day<changeDate))throw Error('Observation phase conflicts with the intervention date.')
  const key=day+'|'+arm;if(seen.has(key))throw Error('Duplicate day/arm');seen.add(key)
  if(![r,c,d].every(x=>/^\d+$/.test(x)))throw Error('Use nonnegative whole-number aggregates.')
  const requested=Number(r),completed=Number(c),disruption_minutes=Number(d)
  if(requested<1||requested>100000||completed>requested||disruption_minutes>1440)throw Error('Out-of-range aggregate values.')
  return {day,phase:phase as Row['phase'],arm:arm as Row['arm'],requested,completed,disruption_minutes}
 })
 const group=(phase:Row['phase'],arm:Row['arm'])=>rows.filter(r=>r.phase===phase&&r.arm===arm).sort((a,b)=>a.day.localeCompare(b.day))
 const bi=group('before','intervention'),ai=group('after','intervention'),bc=group('before','comparison'),ac=group('after','comparison')
 for(const [a,b] of [[bi,bc],[ai,ac]]){
  if(a.length<28||a.length>182||a.length%7!==0||a.length!==b.length||a.some((r,i)=>r.day!==b[i].day))throw Error('Each phase requires 4–26 complete weeks with identical dates for both arms.')
  if(a.some((r,i)=>i>0&&Date.parse(r.day)-Date.parse(a[i-1].day)!==dayMs))throw Error('Missing calendar days; no imputation.')
 }
 if(bi.length!==ai.length)throw Error('Use equal-length baseline and follow-up periods.')
 if(Date.parse(bi[bi.length-1].day)+dayMs!==Date.parse(changeDate)||ai[0].day!==changeDate)throw Error('Baseline must end the day before, and follow-up begin on, the intervention date.')
 const groups={before_intervention:summarize(bi),after_intervention:summarize(ai),before_comparison:summarize(bc),after_comparison:summarize(ac)}
 const result=contrast(groups.before_intervention,groups.after_intervention,groups.before_comparison,groups.after_comparison)
 // Deterministic leave-one-matched-week-out stability; not a confidence interval.
 const weekly=[]
 for(let i=0;i<bi.length/7;i++){
   const exclude=(g:Row[])=>g.filter((_,j)=>Math.floor(j/7)!==i)
   weekly.push(contrast(summarize(exclude(bi)),summarize(exclude(ai)),summarize(exclude(bc)),summarize(exclude(ac))).adjusted_change_pp)
 }
 // Pre-period comparison trend diagnostics (not proof of parallel trends).
 const preweekly=Array.from({length:bi.length/7},(_,i)=>({week:i+1,difference_pp:summarize(bi.slice(i*7,i*7+7)).completion_percent-summarize(bc.slice(i*7,i*7+7)).completion_percent}))
 return {groups,...result,pre_period_weekly_differences:preweekly,leave_one_week_out_range_pp:[Math.min(...weekly),Math.max(...weekly)],intervention_date:changeDate,status:'self_reported_not_independently_verified',method:'Difference in differences of demand-weighted completion rates, with paired calendar days and equal whole-week observation windows. Leave-one-matched-week-out range is a stability diagnostic, not a confidence interval.',limitation:'No randomization, independent source verification or causal attribution. Parallel trends, service comparability, case mix, weather, staffing, spillovers and co-interventions must be reviewed. Not a measured Himweft result until authorized real records are supplied and independently reviewed.'}
}
