'use strict';
function radarNumber(x,d=2){return x==null?'—':Number(x).toFixed(d)}
function radarPlot(rows){
 const points=rows.filter(r=>r.vv_db!=null&&r.vh_db!=null);if(!points.length)return '';
 const W=480,H=220,L=45,R=12,T=25,B=35,t0=Date.parse('2022-01-01'),t1=Date.parse('2022-06-01');
 const vals=points.flatMap(r=>[r.vv_db,r.vh_db]),lo=Math.floor(Math.min(...vals)/5)*5-5,hi=Math.ceil(Math.max(...vals)/5)*5+5;
 const x=d=>L+(Date.parse(d)-t0)/(t1-t0)*(W-L-R),y=v=>T+(hi-v)/(hi-lo)*(H-T-B);
 let s=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="VV und VH Rückstreuung in Dezibel"><text x="45" y="14" font-size="11">VV: blau · VH: orange · dB</text>`;
 for(let j=0;j<=4;j++){let v=lo+(hi-lo)*j/4;s+=`<line x1="${L}" x2="${W-R}" y1="${y(v)}" y2="${y(v)}" stroke="#dce6ec"/><text x="${L-4}" y="${y(v)+4}" text-anchor="end" font-size="10">${v.toFixed(0)}</text>`}
 for(const d of ['2022-01-03','2022-02-01','2022-03-01','2022-04-01','2022-05-01','2022-05-27'])s+=`<text x="${x(d)}" y="${H-10}" text-anchor="middle" font-size="10">${d.slice(8)}.${d.slice(5,7)}.</text>`;
 for(const r of points)for(const [k,col] of [['vv_db','#287bb5'],['vh_db','#d68b39']])s+=`<circle cx="${x(r.day)}" cy="${y(r[k])}" r="4" fill="${col}" opacity="${r.usable?1:.3}"><title>${esc(r.day)} ${k}: ${radarNumber(r[k])} dB · ${r.usable?'nutzbar':'Qualitätsfilter nicht erfüllt'}</title></circle>`;
 return s+'</svg>';
}
function renderRadar(box,data){
 const rows=data?.observations||[];
 if(!rows.length){box.innerHTML='<div class="empty">Keine Radar-Daten in dieser Datenbank. Die aktualisierte map.sqlite verwenden.</div>';return}
 box.innerHTML='<span class="pill">Sentinel-1A · VV / VH · Bahn 94 absteigend</span><div class="notice">Rückstreumesswerte, keine Schadensklassen. Auswertung über Gebäude + 10 m Umgebung; Nachbargebäude und Boden können beitragen.</div>'+radarPlot(rows)+`<p class="small">${rows.length} Aufnahmen. Vorkriegsbasis aus ${data.baseline_count} qualitätsgeprüften Terminen vor 24.02.2022: VV ${radarNumber(data.baseline.vv_db)} dB, VH ${radarNumber(data.baseline.vh_db)} dB. Δ = Abweichung vom Median. Positive und negative Änderungen sind kein eindeutiger Schadensnachweis.</p><div class="tablewrap"><table><tr><th>Datum</th><th>VV / VH (dB)</th><th>ΔVV / ΔVH (dB)</th><th>Zellen / Qualität</th></tr>`+rows.map(r=>`<tr title="${esc(r.scene)}"><td>${esc(r.day)}</td><td>${radarNumber(r.vv_db)} / ${radarNumber(r.vh_db)}</td><td>${radarNumber(r.delta_vv_db)} / ${radarNumber(r.delta_vh_db)}</td><td>${r.vv_count} / ${r.vh_count}<br>${r.usable?'nutzbar':'nicht nutzbar'}</td></tr>`).join('')+'</table></div><p class="small">Qualitätsregel: ≥5 gültige Rasterzellen je Polarisation und vollständige Abdeckung durch den Szenenumriss. Das ist keine Garantie für vollständige gültige Pixelabdeckung. 10-m-Rasterweite ist nicht die tatsächliche räumliche Auflösung. Keine zeitliche Interpolation. Der Datumsregler steuert weiterhin die Referenzkarte; hier ist die vollständige Messreihe sichtbar.</p>';
}
function renderFusion(box,data){
 const rows=data?.pairs||[];
 box.innerHTML='<span class="pill">Optik + Radar · zeitlich verknüpfte Merkmale</span><div class="notice">Hier siehst du zeitlich zugeordnete Messwerte. Der Reiter KI zeigt den Modellvergleich für den 14. März mit weiteren optischen Bändern.</div><p class="small">Je optischer Aufnahme wird ausschließlich die letzte frühere Radaraufnahme verwendet, maximal 12 Tage alt. Optik: ≥5 gültige Pixel und ≥80 % Anteil im Rasterausschnitt. Beide Sensoren haben unterschiedliche Auswertungsflächen (Radar mit 10 m Umgebung). Keine zukünftigen Radarwerte und keine Interpolation.</p>'+(rows.length?`<p>${rows.length} Messwertpaare. Vorkriegsbasis: Optik ${data.optical_baseline_count}, Radar ${data.radar_baseline_count} Termine. Mindestens drei Termine je Basis erforderlich.</p><div class="tablewrap"><table><tr><th>Optik / Radar</th><th>Abstand</th><th>NDVI / ΔNDVI</th><th>ΔVV / ΔVH</th></tr>`+rows.map(r=>`<tr><td>${esc(r.optical_day)}<br>${esc(r.radar_day)}</td><td>${radarNumber(r.lag_days,1)} Tage</td><td>${radarNumber(r.ndvi,3)} / ${radarNumber(r.delta_ndvi,3)}</td><td>${radarNumber(r.delta_vv_db)} / ${radarNumber(r.delta_vh_db)} dB</td></tr>`).join('')+'</table></div>':'<div class="empty">Keine Messwertpaare innerhalb der Qualitäts- und Zeitgrenzen.</div>')+'<p class="small">Δ-Werte beziehen sich auf die gesamte Vorkriegsbasis und dienen der rückblickenden Analyse. Wiederverwendete Radaraufnahmen sind keine unabhängigen neuen Beobachtungen. Für Training und Test müssen Gebäude räumlich getrennt werden.</p>';
}

const modelNames={optical:'Optik',radar:'Radar',fusion:'Fusion'};
function pilotColor(b,k){return !b.pilot?'#d7dfe3':b.pilot[k]>=.5?'#b23835':'#267197'}
function renderPilot(box,b){
 const p=b.pilot, info=meta.pilot;
 if(!info){box.textContent='Für den KI-Vergleich die Datei modell.json neben map.sqlite ablegen und den Server neu starten.';return}
 const label=x=>x>=.5?'Schaden':'Kein sichtbarer Schaden';
 const entries=Object.entries(modelNames);
 const score=x=>x.toFixed(3).replace('.',',');
 box.innerHTML='<span class="pill">KI-Pilot · 14. März 2022</span>'+
 (p?'<h3>UNOSAT · '+label(p.label)+'</h3><p>Testgebiet '+p.fold+' von 5 · Beim Training für diese Schätzung war das Gebiet ausgeschlossen.</p><table><tr><th>Modell</th><th>Schätzung</th><th>Score</th></tr>'+entries.map(([k,v])=>'<tr><td>'+v+'</td><td>'+label(p[k])+'</td><td>'+score(p[k])+'</td></tr>').join('')+'</table><p class="small">Ab 0,5 wird Schaden angezeigt. Die Scores sind keine kalibrierten Wahrscheinlichkeiten.</p>':'<p class="notice">Dieses Gebäude gehört nicht zur Teststichprobe. Sein Zustand bleibt im Modell offen.</p>')+
 '<h3>Vergleich über '+info.n+' Gebäude</h3><table><tr><th>Modell</th><th>Precision</th><th>Recall</th><th>F1</th></tr>'+entries.map(([k,v])=>{let m=info.metrics[k];return '<tr><td>'+v+'</td><td>'+score(m.precision_score)+'</td><td>'+score(m.recall_score)+'</td><td>'+score(m.f1_score)+'</td></tr>'}).join('')+'</table><p class="small">Livoberezhnyi · Optik vom 13.03., Radar vom 04.03. im Vergleich zu Messungen vor dem 24.02. Die Modelle unterscheiden mäßige bis vollständige Schäden von keinem sichtbaren Schaden. Der Stichtag bleibt fest. Der genaue Schadenstag und der Schweregrad sind unbekannt.</p>';
}
