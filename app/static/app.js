(function(){
var $=function(i){return document.getElementById(i)},S={lift:0,seed:1,daily:200},cfg,R,rid=0;
var COL={fixed:'#8a8f99',peek:'#c4452f',bonferroni:'#b78a00',obf:'#1f8f5f'};
var LD={0:'No true effect: B is the same as A. Any "winner" is a false alarm.',0.05:'B converts 5% better than A (10.0% vs 10.5%).',0.1:'B converts 10% better than A (10.0% vs 11.0%).',0.2:'B converts 20% better than A (10.0% vs 12.0%).'};
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function short(k){return cfg.policies[k].split(' (')[0]}
function lab(l){return l===0?'None':'+'+Math.round(l*100)+'%'}
function chips(){$('lifts').innerHTML=cfg.lifts.map(function(l){return '<button type="button" class="chip'+(S.lift===l?' on':'')+'" data-k="'+l+'">'+lab(l)+'</button>'}).join('');
 $('lifts').querySelectorAll('.chip').forEach(function(b){b.onclick=function(){S.lift=parseFloat(b.dataset.k);chips();load()}});$('ldesc').textContent=LD[S.lift]}
function draw(){var W=360,H=230,pl=30,pr=6,pt=8,pb=22,d=R.days,top=4.5;
 function X(k){return pl+(k-1)/(d-1)*(W-pl-pr)}function Y(v){v=Math.max(-top,Math.min(top,v));return pt+(1-(v+top)/(2*top))*(H-pt-pb)}
 var s='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="Z-score paths of simulated experiments with stopping boundaries">';
 [-4,-2,0,2,4].forEach(function(v){s+='<line x1="'+pl+'" x2="'+(W-pr)+'" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="'+(v===0?'#cfc6d8':'#ece6f1')+'"/><text x="'+(pl-4)+'" y="'+(Y(v)+3)+'" font-size="9" text-anchor="end" fill="#6e6678">'+v+'</text>'});
 R.paths.forEach(function(p){s+='<polyline fill="none" stroke="#9b8fb0" stroke-opacity=".6" stroke-width="1.2" points="'+p.map(function(v,i){return X(i+1).toFixed(1)+','+Y(v).toFixed(1)}).join(' ')+'"/>'});
 ['peek','bonferroni','obf'].forEach(function(k){var b=R.boundaries[k];[1,-1].forEach(function(sg){s+='<polyline fill="none" stroke="'+COL[k]+'" stroke-width="2" stroke-dasharray="5 3" points="'+b.map(function(v,i){return X(i+1).toFixed(1)+','+Y(sg*v).toFixed(1)}).join(' ')+'"/>'})});
 s+='<text x="'+pl+'" y="'+(H-6)+'" font-size="9" fill="#6e6678">day 1</text><text x="'+(W-pr)+'" y="'+(H-6)+'" font-size="9" text-anchor="end" fill="#6e6678">day '+d+'</text></svg>';
 $('chart').innerHTML=s;
 $('legend').innerHTML='<span><i style="border-color:#9b8fb0;border-top-style:solid"></i>one experiment</span>'+['peek','bonferroni','obf'].map(function(k){return '<span><i style="border-color:'+COL[k]+'"></i>'+esc(short(k))+' boundary</span>'}).join('')}
function render(){var r=R.results,nul=R.lift===0;
 var ks=['fixed','peek','bonferroni','obf'];
 $('stats').innerHTML=ks.map(function(k){return '<div class="stat'+(k==='peek'&&nul?' bad':'')+'"><b>'+r[k].declared_pct.toFixed(1)+'%</b><span>'+esc(short(k)).toUpperCase()+'</span></div>'}).join('');
 $('rnote').textContent=R.sims+' simulated tests, '+R.daily+' visitors per arm per day for '+R.days+' days. '+(nul?'No true effect, so every declared win is a false alarm. Target: about 5%.':'A true effect exists, so this is the share of tests that declared a win.');
 $('scores').innerHTML='<table><tr><th>Rule</th><th class="n">'+(nul?'False alarms':'Declared win')+'</th><th class="n">Avg stop day</th></tr>'+ks.map(function(k){return '<tr><td>'+esc(cfg.policies[k])+'</td><td class="n">'+r[k].declared_pct.toFixed(1)+'%</td><td class="n">'+r[k].avg_stop_day.toFixed(1)+'</td></tr>'}).join('')+'</table>';
 draw()}
function load(){var my=++rid;$('chart').innerHTML='<p class="muted">Simulating...</p>';
 fetch('/api/run?lift='+S.lift+'&daily='+S.daily+'&seed='+S.seed).then(function(r){return r.json()}).then(function(r){if(my!==rid||r.detail)return;R=r;render()}).catch(function(){$('chart').innerHTML='<p class="err">Could not load. The free server may be waking up.</p>'})}
function bench(){fetch('/api/benchmark').then(function(r){return r.json()}).then(function(b){
 var ks=['fixed','peek','bonferroni','obf'],ls=Object.keys(b.by_lift);
 var h='<p class="muted">'+b.sims+' simulated tests per row, '+b.daily+' visitors per arm per day, '+b.days+' days, base rate '+Math.round(b.base*100)+'%. Share of tests that declared a win (average stop day in brackets).</p><div class="tblw"><table><tr><th>True effect</th>'+ks.map(function(k){return '<th class="n">'+esc(short(k).replace('Look ','').replace('daily, ',''))+'</th>'}).join('')+'</tr>';
 ls.forEach(function(l){h+='<tr><td>'+lab(parseFloat(l))+'</td>'+ks.map(function(k){var x=b.by_lift[l][k];return '<td class="n">'+x.declared_pct.toFixed(1)+'% ('+x.avg_stop_day.toFixed(1)+')</td>'}).join('')+'</tr>'});
 $('bench').innerHTML=h+'</table></div>'}).catch(function(){$('bench').innerHTML='<p class="err">Benchmark unavailable.</p>'})}
$('daily').oninput=function(){$('dv').textContent=this.value};
$('daily').onchange=function(){S.daily=parseInt(this.value,10);load()};
$('ns').onclick=function(){S.seed=S.seed%9999+1;$('sd').textContent=S.seed;load()};
function num(i){return parseInt($(i).value.replace(/[, ]/g,''),10)}
$('ce').onclick=function(){$('an').value=5000;$('ac').value=500;$('bn').value=5000;$('bc').value=560};
$('ck').onclick=function(){$('co').innerHTML='<p class="muted">Running...</p>';
 fetch('/api/check',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({a_n:num('an'),a_conv:num('ac'),b_n:num('bn'),b_conv:num('bc')})}).then(function(r){return r.json().then(function(j){return {ok:r.ok,j:j}})}).then(function(o){
  if(!o.ok){$('co').innerHTML='<p class="err">'+esc(typeof o.j.detail==='string'?o.j.detail:'Enter whole numbers in all four boxes.')+'</p>';return}
  var j=o.j;$('co').innerHTML='A '+(j.rate_a*100).toFixed(2)+'% vs B '+(j.rate_b*100).toFixed(2)+'%. z = '+j.z.toFixed(2)+', p = '+(j.p<0.0001?'< 0.0001':j.p.toFixed(4))+'. 95% interval for B minus A: '+(j.diff_ci_95[0]*100).toFixed(2)+' to '+(j.diff_ci_95[1]*100).toFixed(2)+' percentage points. '+(j.p<0.05?'Below 0.05 for a test planned in advance.':'Not below 0.05.')}).catch(function(){$('co').innerHTML='<p class="err">Could not reach the server.</p>'})};
$('ss').onclick=function(){fetch('/api/sample-size?base='+encodeURIComponent($('sb').value)+'&lift='+encodeURIComponent($('sl').value)).then(function(r){return r.json().then(function(j){return {ok:r.ok,j:j}})}).then(function(o){
  if(!o.ok){$('so').innerHTML='<p class="err">'+esc(typeof o.j.detail==='string'?o.j.detail:'Enter numbers like 0.10.')+'</p>';return}
  $('so').innerHTML='About <b>'+o.j.per_arm.toLocaleString()+'</b> visitors per arm for 95% confidence and 80% power, with one look at the end.'}).catch(function(){$('so').innerHTML='<p class="err">Could not reach the server.</p>'})};
fetch('/api/config').then(function(r){return r.json()}).then(function(c){cfg=c;chips();load();bench()}).catch(function(){$('chart').innerHTML='<p class="err">The free server is waking up. Reload in a minute.</p>'});
})();
