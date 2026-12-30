// Run the embedded dashboard script with a minimal DOM, then export its SVG charts.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const src=fs.readFileSync('dashboard.html','utf8');
const nodes=Object.fromEntries([...src.matchAll(/ id="(\w+)"/g)].map(m=>[m[1],{value:'',style:{}}]));
for(const [key,val] of Object.entries({scope:'all',scenario:'20',trendBy:'rev',rankBy:'profit',group:'line'})) nodes[key].value=val;
const document={getElementById:k=>nodes[k],addEventListener:()=>{}};
const ctx=vm.createContext({document,assert,console});
vm.runInContext(src.split('<script>')[1].split('</script>')[0],ctx);
vm.runInContext(`
assert.equal(rows.length,1367);
assert.ok($('whatif').textContent.includes('11,716,228.33'));
assert.equal(stats(rows).rev.toFixed(2),'14042822.91');
assert.equal(stats(rows).profit.toFixed(2),'1880038.03');
assert.equal(stats(rows).issues,43);
assert.equal(stats(rows).known,374);
assert.equal(pct(stats(rows).margin),'13.39%');
$('line').value='Basketball';render();
assert.ok($('corr').textContent.includes('0.055'));
assert.equal(table[1][1],295);
$('scope').value='observed';render();assert.equal(table[1][1],92);
$('reset').onclick();
let tested=0,empty=0;
for (const scope in rules){
 $('scope').value=scope;
 for (const k of dims){
  for(const key of levels(rows,k)){
   $(k).value=key;render();tested++;
   const expected=rows.filter(x=>rules[scope](x)&&x[k]===key).length;
   assert.equal(table.slice(1).reduce((s,r)=>s+r[1],0),expected);
  }
  $(k).value='';
 }
}
for(const year of levels(rows,'year')) for(const city of levels(rows,'city'))
 for(const channel of levels(rows,'channel')) for(const line of levels(rows,'line')){
  for(const key of dims)$(key).value=({year,city,channel,line})[key];
  $('scope').value='complete';render();tested++;
  if(!table.length){assert.equal($('panel').hidden,true);empty++;continue}
  assert.ok(!['trend','rank','scatter','body'].some(k=>/NaN|="[-]?Infinity"|undefined/.test($(k).innerHTML)));
 }
assert.ok(empty>0);
$('reset').onclick();
for(const k of ['rev','profit','n']){$('trendBy').value=k;render()}
for(const k of ['profit','avg','margin','rev']){$('rankBy').value=k;render()}
for(const k of ['month','city','channel','line','product']){$('group').value=k;render();assert.equal(table.length,1+levels(rows,k).length)}
assert.ok(!rank([{line:'Free',revenue:0,profit:0,missing_discount:0}],'margin').includes('NaN'));
$('reset').onclick();
console.log(tested+' filter checks, '+empty+' empty combinations.');
`,ctx);
if(process.argv.includes('--preview')){
 const chart=(id,x,y,w,h)=>nodes[id].innerHTML.replace('<svg ',`<svg x="${x}" y="${y}" width="${w}" height="${h}" font-size="12" `);
 const text=(x,y,t,s,w=500,c='#133b32')=>`<text x="${x}" y="${y}" font-size="${s}" fill="${c}" font-weight="${w}">${t}</text>`;
 const box=(x,y,w,h,c='#fff')=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="15" fill="${c}"/>`;
 const stats=[...nodes.stats.innerHTML.matchAll(/<span class="k">(.*?)<\/span><strong>(.*?)<\/strong>/g)];
 const metrics=stats.map(([,title,num],i)=>box(28+i*288,161,278,97,i?'#fff':'#d2f878')+text(48+i*288,191,title.toUpperCase(),13,700)+text(48+i*288,232,num,32,700)).join('');
 const image=`<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="638" viewBox="0 0 1200 638" font-family="Arial, sans-serif">
 ${box(0,0,1200,638,'#eef0ee')}${box(28,22,1142,125,'#102d28')}
 ${text(53,59,'///   RETAIL ANALYTICS    /    INDIA',15,700,'#cdf66f')}${text(53,114,'Nike sales in focus',44,700,'white')}
 ${text(902,63,'JUL 2023  –  JUL 2025',16,700,'#cdf66f')}${text(902,105,'Synthetic coursework sample',16,400,'white')}
 ${metrics}${box(28,272,648,305)}${box(689,272,481,305)}
 ${text(50,310,'Monthly revenue · INR',21,700)}${text(710,310,'Total profit by product line · INR',21,700)}
 ${chart('trend',43,324,610,232)}${chart('rank',710,332,434,190)}
 ${text(710,550,'Profit per order is highest in Soccer.',15)}
 ${text(31,610,'Only 83 orders have all three pricing inputs recorded. Revenue and margins depend on imputation.',16,500)}
 ${text(995,610,'Diyar Shakenbayev',16,700)}</svg>`;
 fs.writeFileSync('results/overview.svg',image);
}
