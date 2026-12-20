const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync('Working Data/Stock/Atlas.html','utf8');
const js=html.split('<script>')[1].split('</script>')[0];
function element(){return {style:{},value:'',append(){},add(){},replaceChildren(){this.value=''},createTHead:element,createTBody:element,insertRow:element,insertCell:element,appendChild:element}}
const dom={};
vm.runInNewContext(js+`
assert.equal(fields.length,898);
assert.equal(players.length,2009);
assert.equal(fields.filter(x=>x.table==='PLAY').length,115);
el('proof').value='Disputed';show();
assert(el('count').textContent.startsWith('12 fields'));
assert.equal(fields.find(x=>x.table==='PLAY'&&x.field==='PSXP').ps2Equal,'81/1734');
assert.equal(fields.find(x=>x.field==='PLHY').decodedMin,-31);
assert(fields.find(x=>x.table==='PCOF'&&x.field==='caya').note.includes('114/114'));
mode.selectedIndex=1;setup();q.value='Peyton Manning';show();
assert(el('count').textContent.startsWith('1 players'));
detail(players.find(p=>p.Name==='Peyton Manning'));
assert.equal(links.PSOF.find(r=>r.PGID===678).YearEstimate,1998);
assert(links.PSOF.some(r=>r.suya<0));
`,{document:{getElementById:k=>dom[k]??=element(),createElement:element},Option:function(){},assert});
console.log('Viewer smoke test passed')
